"""
End of the run: logs the summary and, if REPORT_CHAT is set, sends it over WhatsApp
(before the engine closes WhatsApp Web).
"""
import logging

import whatsapp
from framework_core import AppContext, RunSummary
from init_all_applications import SYSTEM
from robot_settings import report_settings

log = logging.getLogger(__name__)


def build_report(summary: RunSummary) -> str:
    """Short report. References only, no message texts (they may contain personal data)."""
    c = summary.counts
    lines = [
        f"WhatsApp Sender: {c['success']} sent, {c['business_exception']} business errors, "
        f"{c['system_exception']} system errors, {c['invalid_item']} invalid items.",
    ]
    if summary.needs_review:
        refs = ", ".join(str(i.reference) for i in summary.needs_review)
        lines.append(f"Check by hand (left In Progress): {refs}")
    failed = [i for i in summary.business_exceptions if isinstance(i.error_message, str)]
    for item in failed[:10]:
        lines.append(f"- {item.reference}: {item.error_message}")
    if len(failed) > 10:
        lines.append(f"- ... and {len(failed) - 10} more")
    for error in summary.errors:
        lines.append(f"Run error ({error.stage}): {error.message}")
    if summary.end_reason is not None:
        lines.append(f"End: {summary.end_reason.value}")
    return "\n".join(lines)


def end_process(summary: RunSummary, config: dict, apps: AppContext) -> None:
    log.info("[EndProcess] Run summary:\n%s", summary.text())

    settings = report_settings()
    if not settings["chat"]:
        return
    if not summary.items and not summary.errors and not settings["when_empty"]:
        log.info("[EndProcess] Nothing processed: no report sent.")
        return
    if SYSTEM not in apps.systems:
        log.warning("[EndProcess] WhatsApp is not open: report not sent.")
        return

    timeouts = config.get("whatsapp", {})
    page = apps.page(SYSTEM)
    whatsapp.open_chat(page, settings["chat"], timeouts.get("chat_open_timeout_seconds", 30))
    whatsapp.send_message(page, build_report(summary), [], timeouts.get("send_timeout_seconds", 90))
    log.info("[EndProcess] Report sent to '%s'.", settings["chat"])
