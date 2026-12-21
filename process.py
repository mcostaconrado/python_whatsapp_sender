"""
Equivalent to Process.xaml: sends ONE WhatsApp message (text and/or attachments).

Payload (transaction_item.specific_content):
    chat_name      chat or phone number to send to (required)
    message_text   text (required when there are no attachments)
    attachments    list of file paths (optional; relative paths are relative to the robot's folder)
    timeout        seconds to wait for the send confirmation (optional)
Items added by the v1 Sender use Portuguese keys (nome_conversa, mensagem_texto, anexos): still accepted.
"""
import logging
from dataclasses import dataclass, field

import whatsapp
from framework_core import AppContext, BusinessRuleException, QueueItem, resolve_path
from init_all_applications import SYSTEM

log = logging.getLogger(__name__)

# English key -> key used by the v1 Sender
_V1_KEYS = {"chat_name": "nome_conversa", "message_text": "mensagem_texto", "attachments": "anexos"}


@dataclass
class Message:
    chat_name: str
    text: str = ""
    attachments: list[str] = field(default_factory=list)
    send_timeout_seconds: int = 90


def _get(payload: dict, key: str):
    value = payload.get(key)
    if value is None and key in _V1_KEYS:
        value = payload.get(_V1_KEYS[key])
    return value


def read_message(payload: dict, default_timeout: int = 90) -> Message:
    """Validates the item's data. Anything wrong is a Business Exception (no retry)."""
    chat_name = str(_get(payload, "chat_name") or "").strip()
    if not chat_name:
        raise BusinessRuleException("Chat name not specified")

    text = _get(payload, "message_text")
    text = "" if text is None else str(text)

    attachments = _get(payload, "attachments") or []
    if isinstance(attachments, str):
        attachments = [attachments]
    paths = [str(resolve_path(str(a).strip())) for a in attachments if str(a).strip()]
    missing = [p for p in paths if not resolve_path(p).is_file()]
    if missing:
        raise BusinessRuleException(f"Attachment file(s) not found: {'; '.join(missing)}")

    if not paths and not text.strip():
        raise BusinessRuleException("Nothing to send: no text and no attachments")

    raw_timeout = payload.get("timeout")
    try:
        timeout = default_timeout if raw_timeout in (None, "") else int(float(raw_timeout))
    except (TypeError, ValueError):
        raise BusinessRuleException(f"Invalid timeout: {raw_timeout!r}") from None
    if timeout <= 0:
        raise BusinessRuleException(f"Invalid timeout: {raw_timeout!r}")

    return Message(chat_name, text, paths, timeout)


def process(transaction_item: QueueItem, config: dict, apps: AppContext) -> None:
    settings = config.get("whatsapp", {})
    message = read_message(transaction_item.specific_content,
                           default_timeout=settings.get("send_timeout_seconds", 90))
    log.info("[Process] Sending to '%s' (%d attachment(s)).", message.chat_name, len(message.attachments))

    page = apps.page(SYSTEM)
    whatsapp.open_chat(page, message.chat_name, settings.get("chat_open_timeout_seconds", 30))
    whatsapp.send_message(page, message.text, message.attachments, message.send_timeout_seconds)
    log.info("[Process] Message sent.")
