"""
WhatsApp Web helpers for this robot.

All browser work is done by the whatsapp_utils library; this module only adapts it to the robot:
- open_whatsapp passes the profile folder from .env (a scheduler may start the robot in any folder).
- Each whatsapp_utils module defines its own BusinessRuleException; they are converted into
  framework_core's (otherwise the engine would treat them as System Exceptions and retry).
"""
import logging
from pathlib import Path

from framework_core import BusinessRuleException

log = logging.getLogger(__name__)


class WhatsAppDisconnected(BusinessRuleException):
    """The profile is not logged in (QR code screen). Someone must scan the QR code once."""


class SendNotConfirmed(BusinessRuleException):
    """
    The message was submitted but WhatsApp did not confirm it in time.
    A Business Exception on purpose: retrying could send the message twice.
    """


class WhatsAppProfileNotFound(FileNotFoundError):
    """The profile folder does not exist: nobody has logged in with login_whatsapp.py yet."""


def check_profile(user_data_dir: Path, profile_directory: str) -> None:
    """
    Stops with a clear message instead of letting Edge create a new, empty profile
    (which would only show the QR code and look like a lost session).
    """
    profile = Path(user_data_dir) / profile_directory
    if not profile.is_dir():
        raise WhatsAppProfileNotFound(
            f"WhatsApp profile not found: {profile}. Run 'python login_whatsapp.py' once and scan the "
            f"QR code (or fix WHATSAPP_USER_DATA_DIR / WHATSAPP_PROFILE_DIRECTORY in .env).")


def open_whatsapp(playwright, user_data_dir: Path, profile_directory: str,
                  timeout_seconds: int = 600, browser_timeout_seconds: int = 180):
    """
    Opens WhatsApp Web (whatsapp_utils.AbreWhatsApp.abrir_whatsapp) with the profile folder from .env.
    Returns (context, page). Raises WhatsAppProfileNotFound if the profile does not exist, and
    WhatsAppDisconnected (no retry) when the QR code is shown.
    """
    from whatsapp_utils.AbreWhatsApp import abrir_whatsapp
    check_profile(user_data_dir, profile_directory)
    try:
        return abrir_whatsapp(
            playwright,
            nome_pasta_perfil=profile_directory,
            timeout_global_seg=timeout_seconds,
            timeout_navegador_seg=browser_timeout_seconds,
            user_data_dir=user_data_dir,
        )
    except Exception as e:
        if _is_utils_business_error(e):
            raise WhatsAppDisconnected(
                "WhatsApp Web is disconnected: run 'python login_whatsapp.py' and scan the QR code") from e
        raise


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
