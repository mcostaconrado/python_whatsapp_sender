"""end_process.py: report text and when it is sent (fakes only)."""
from conftest import fake_init
from end_process import build_report, end_process
from framework_core import AppContext, EndReason, ItemOutcome, ItemResult, QueueStatus, RunError, RunSummary


def summary_with_items() -> RunSummary:
    summary = RunSummary(run_id="r", process_name="WhatsApp_Sender", end_reason=EndReason.QUEUE_EMPTY)
    summary.items = [
        ItemResult(1, "WI-1", ItemOutcome.SUCCESS, QueueStatus.SUCCESS),
        ItemResult(2, "WI-2", ItemOutcome.BUSINESS_EXCEPTION, QueueStatus.FAILED,
                   error_message="Chat name not specified"),
        ItemResult(3, "WI-3", ItemOutcome.SUCCESS, None),  # status not recorded
    ]
    return summary


def test_report_text():
    report = build_report(summary_with_items())
    assert report.startswith("WhatsApp Sender: 2 sent, 1 business errors")
    assert "Check by hand (left In Progress): WI-3" in report
    assert "- WI-2: Chat name not specified" in report
    assert "End: QueueEmpty" in report


def test_report_includes_run_errors():
    summary = RunSummary(run_id="r", process_name="p", end_reason=EndReason.INIT_ERROR)
    summary.errors = [RunError("INIT", "WhatsAppDisconnected", "WhatsApp Web is disconnected")]
    assert "Run error (INIT): WhatsApp Web is disconnected" in build_report(summary)


def run_end(summary, fake_whatsapp, open_whatsapp=True):
    apps, config = AppContext(), {}
    if open_whatsapp:
        fake_init(config, apps)
    end_process(summary, config, apps)
    return fake_whatsapp.sent


def test_no_report_chat_sends_nothing(fake_whatsapp):
    assert run_end(summary_with_items(), fake_whatsapp) == []


def test_report_sent_to_report_chat(fake_whatsapp, monkeypatch):
    monkeypatch.setenv("REPORT_CHAT", "Ops team")
    [(chat, text, attachments, _)] = run_end(summary_with_items(), fake_whatsapp)
    assert chat == "Ops team" and text.startswith("WhatsApp Sender:") and attachments == []


def test_empty_run_sends_no_report_unless_asked(fake_whatsapp, monkeypatch):
    monkeypatch.setenv("REPORT_CHAT", "Ops team")
    empty = RunSummary(run_id="r", process_name="p", end_reason=EndReason.QUEUE_EMPTY)
    assert run_end(empty, fake_whatsapp) == []
    monkeypatch.setenv("REPORT_WHEN_EMPTY", "true")
    assert len(run_end(empty, fake_whatsapp)) == 1


def test_no_report_when_whatsapp_did_not_open(fake_whatsapp, monkeypatch):
    monkeypatch.setenv("REPORT_CHAT", "Ops team")
    assert run_end(summary_with_items(), fake_whatsapp, open_whatsapp=False) == []
