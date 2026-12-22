"""
Equivalent to Process.xaml: sends ONE WhatsApp message (text and/or attachments).

The queue items are written by other robots with whatsapp_sender_client (the message contract);
this robot reads them with the same library, so both sides always agree on the format.
Items queued before the contract existed (no "contract_version", v1 Portuguese keys) are still read.
"""
import logging
from dataclasses import dataclass, field

import whatsapp
from framework_core import AppContext, BusinessRuleException, QueueItem, project_root
from init_all_applications import SYSTEM
from whatsapp_sender_client import InvalidMessageError, WhatsAppMessage

log = logging.getLogger(__name__)


@dataclass
class Message:
    """A message ready to send: absolute attachment paths and a definite time limit."""
    chat_name: str
    text: str = ""
    attachments: list[str] = field(default_factory=list)
    send_timeout_seconds: int = 90


def read_message(payload: dict, default_timeout: int = 90) -> Message:
    """Validates the item against the contract. Anything wrong is a Business Exception (no retry)."""
    try:
        message = WhatsAppMessage.from_payload(payload)
        # Relative paths (old items) are relative to this robot's folder
        message.check_attachments(project_root())
    except InvalidMessageError as e:
        raise BusinessRuleException(str(e)) from e
    return Message(
        chat_name=message.chat_name,
        text=message.text,
        attachments=message.resolved_attachments(project_root()),
        send_timeout_seconds=message.timeout_seconds or default_timeout,
    )


def process(transaction_item: QueueItem, config: dict, apps: AppContext) -> None:
    settings = config.get("whatsapp", {})
    message = read_message(transaction_item.specific_content,
                           default_timeout=settings.get("send_timeout_seconds", 90))
    log.info("[Process] Sending to '%s' (%d attachment(s)).", message.chat_name, len(message.attachments))

    page = apps.page(SYSTEM)
    whatsapp.open_chat(page, message.chat_name, settings.get("chat_open_timeout_seconds", 30))
    whatsapp.send_message(page, message.text, message.attachments, message.send_timeout_seconds)
    log.info("[Process] Message sent.")
