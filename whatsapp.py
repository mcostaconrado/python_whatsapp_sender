"""
WhatsApp Web helpers for this robot.

- open_whatsapp: opens WhatsApp Web in Edge with a persistent profile (keeps the login).
  Same logic as whatsapp_utils.AbreWhatsApp.abrir_whatsapp, but the profile folder comes from .env
  instead of the current folder (a scheduler may start the robot anywhere).
- open_chat / send_message: call whatsapp_utils unchanged and convert its own BusinessRuleException
  classes into framework_core's (otherwise the engine would treat them as System Exceptions and retry).
"""
import logging
import re
import time
from pathlib import Path

from framework_core import BusinessRuleException

log = logging.getLogger(__name__)

WHATSAPP_URL = "https://web.whatsapp.com/"


class WhatsAppDisconnected(BusinessRuleException):
    """The profile is not logged in (QR code screen). Someone must scan the QR code once."""


class SendNotConfirmed(BusinessRuleException):
    """
    The message was submitted but WhatsApp did not confirm it in time.
    A Business Exception on purpose: retrying could send the message twice.
    """


def open_whatsapp(playwright, user_data_dir: Path, profile_directory: str,
                  timeout_seconds: int = 600, browser_timeout_seconds: int = 180):
    """
    Opens WhatsApp Web and waits until the chat list (logged in) or the QR code (disconnected)
    appears. Retries on browser errors until timeout_seconds. Returns (context, page).
    Raises WhatsAppDisconnected without retrying when the QR code is shown.

    The caller registers the context in the AppContext right away, so it is always closed.
    """
    start = time.monotonic()
    while True:
        if time.monotonic() - start >= timeout_seconds:
            raise TimeoutError(f"WhatsApp Web did not open within {timeout_seconds}s")

        context = None
        try:
            context = playwright.chromium.launch_persistent_context(
                user_data_dir=str(user_data_dir),
                channel="msedge",
                headless=False,
                no_viewport=True,
                args=["--start-maximized", f"--profile-directory={profile_directory}"],
                timeout=browser_timeout_seconds * 1000,
            )
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(WHATSAPP_URL, timeout=browser_timeout_seconds * 1000, wait_until="domcontentloaded")

            disconnected = page.locator("#app div").filter(
                has_text=re.compile(r"^(Scan to log in|Escaneie para entrar)$"))
            logged_in = page.locator('span[aria-label="WhatsApp"]').first

            while True:
                if time.monotonic() - start >= timeout_seconds:
                    raise TimeoutError(f"WhatsApp Web did not open within {timeout_seconds}s")
                if disconnected.first.is_visible(timeout=1000):
                    raise WhatsAppDisconnected(
                        "WhatsApp Web is disconnected: open the robot's profile and scan the QR code")
                if logged_in.is_visible(timeout=1000):
                    logged_in.click()
                    page.keyboard.press("Escape")
                    log.info("WhatsApp Web opened.")
                    return context, page
                time.sleep(0.5)

        except WhatsAppDisconnected:
            if context:
                context.close()
            raise
        except TimeoutError:
            if context:
                context.close()
            raise
        except Exception as e:
            log.warning("Failed to open WhatsApp Web, trying again: %s", e)
            if context:
                context.close()
            time.sleep(2)


def _is_utils_business_error(error: Exception) -> bool:
    """whatsapp_utils defines its own BusinessRuleException in each module."""
    return type(error).__name__ == "BusinessRuleException" and not isinstance(error, BusinessRuleException)


def open_chat(page, chat_name: str, timeout_seconds: int) -> None:
    """Opens the chat (searching for it if needed). No access to the chat = Business Exception."""
    from whatsapp_utils.AbreConversa import abrir_conversa
    try:
        abrir_conversa(page, chat_name, timeout_seconds)
    except Exception as e:
        if _is_utils_business_error(e):
            raise BusinessRuleException(f"No access to the chat '{chat_name}'") from e
        raise


def send_message(page, text: str, attachments: list[str], timeout_seconds: int) -> None:
    """
    Sends the text and/or attachments in the open chat and waits for the confirmation.
    Errors BEFORE the message is submitted stay System Exceptions (safe to retry).
    No confirmation AFTER submitting it = SendNotConfirmed (Business Exception: never resent automatically).
    """
    from whatsapp_utils.EnviaMensagem import enviar_mensagem
    try:
        enviar_mensagem(page, text, attachments, timeout_seconds)
    except TimeoutError as e:
        # Only raised by enviar_mensagem after pressing Send (Playwright's own timeouts are another class)
        raise SendNotConfirmed(
            f"Message submitted but not confirmed within {timeout_seconds}s: check the chat before resending"
        ) from e
    except Exception as e:
        if _is_utils_business_error(e):
            raise BusinessRuleException(str(e)) from e
        raise
