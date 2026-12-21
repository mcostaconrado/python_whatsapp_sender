"""The whole Sender run with framework_core.testing (in-memory queue, fake WhatsApp)."""
from conftest import fake_init
from end_process import end_process
from framework_core import ItemOutcome, QueueStatus
from framework_core.testing import run_robot
from process import process
from whatsapp import SendNotConfirmed


def test_mixed_items_and_report(fake_whatsapp):
    items = [
        {"chat_name": "Team", "message_text": "Hello"},
        {"chat_name": "", "message_text": "no chat"},             # business exception
        {"nome_conversa": "Old item", "mensagem_texto": "Oi"},    # v1 payload
    ]
    result = run_robot(fake_init, process, end_process, items=items, env={"REPORT_CHAT": "Ops team"})
    assert result.exit_code == 0
    assert [i.outcome for i in result.summary.items] == [
        ItemOutcome.SUCCESS, ItemOutcome.BUSINESS_EXCEPTION, ItemOutcome.SUCCESS]
    chats = [chat for chat, *_ in fake_whatsapp.sent]
    assert chats == ["Team", "Old item", "Ops team"]           # 2 messages + the report
    assert fake_whatsapp.sent[-1][1].startswith("WhatsApp Sender: 2 sent, 1 business errors")


def test_send_not_confirmed_is_not_retried(fake_whatsapp):
    fake_whatsapp.fail_send = SendNotConfirmed("Message submitted but not confirmed")
    result = run_robot(fake_init, process, items=[{"chat_name": "Team", "message_text": "Hi"}], max_retries=2)
    [item] = result.summary.items                              # one attempt only
    assert item.outcome == ItemOutcome.BUSINESS_EXCEPTION and item.queue_status == QueueStatus.FAILED


def test_chat_open_failure_is_retried_by_the_queue(fake_whatsapp):
    fake_whatsapp.fail_open = TimeoutError("chat did not open")
    fake_whatsapp.fail_open_times = 1
    result = run_robot(fake_init, process, items=[{"chat_name": "Team", "message_text": "Hi"}], max_retries=1)
    assert [i.queue_status for i in result.summary.items] == [QueueStatus.RETRIED, QueueStatus.SUCCESS]
    assert len(fake_whatsapp.sent) == 1


def test_whatsapp_disconnected_ends_the_run_at_init(fake_whatsapp):
    from whatsapp import WhatsAppDisconnected

    def init_disconnected(config, apps):
        raise WhatsAppDisconnected("WhatsApp Web is disconnected")

    result = run_robot(init_disconnected, process, end_process, items=[{"chat_name": "T", "message_text": "x"}],
                       env={"REPORT_CHAT": "Ops team"})
    assert result.exit_code == 1
    assert result.summary.errors[0].message == "WhatsApp Web is disconnected"
    assert result.queue.status_of(1) == QueueStatus.NEW       # nothing taken from the queue
    assert fake_whatsapp.sent == []                            # no WhatsApp: no report either
