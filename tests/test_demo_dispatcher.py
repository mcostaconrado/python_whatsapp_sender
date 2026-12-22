"""tools/demo_dispatcher.py: one contract message per ACME work item (no browser; get_source_data is not run)."""
import pytest

from framework_core import run_dispatcher
from framework_core.testing import FakeQueue
from process import read_message
from tools.demo_dispatcher import build_queue_item, format_message
from whatsapp_sender_client import CONTRACT_VERSION

ROW = {"WIID": "123456", "Description": "Check invoice", "Status": "Open"}


@pytest.fixture
def acme_env(monkeypatch, isolated_env):
    monkeypatch.setenv("ACME_CHAT_NAME", "Team")
    return isolated_env


def test_build_queue_item_uses_the_contract(acme_env):
    payload, reference, priority = build_queue_item(ROW)
    assert reference == "ACME-123456" and priority == 1
    assert payload == {"contract_version": CONTRACT_VERSION, "chat_name": "Team", "attachments": [],
                       "message_text": "WIID: 123456\nDescription: Check invoice\nStatus: Open"}


def test_what_the_demo_queues_is_what_the_sender_reads(acme_env):
    message = read_message(build_queue_item(ROW)[0])
    assert message.chat_name == "Team" and message.text.startswith("WIID: 123456")


def test_attachment_from_settings_becomes_an_absolute_path(acme_env, monkeypatch):
    monkeypatch.setenv("ACME_ATTACHMENT", "files/report.pdf")
    assert build_queue_item(ROW)[0]["attachments"] == [str((acme_env / "files" / "report.pdf").resolve())]


def test_row_without_wiid_is_refused(acme_env):
    with pytest.raises(ValueError, match="WIID"):
        build_queue_item({"Description": "x"})


def test_chat_name_is_required(isolated_env):
    with pytest.raises(ValueError, match="ACME_CHAT_NAME"):
        build_queue_item(ROW)


def test_format_message():
    assert format_message({"a": 1, "b": "x"}) == "a: 1\nb: x"


def test_demo_fills_a_fake_queue(acme_env):
    queue = FakeQueue()
    code = run_dispatcher(lambda config: [ROW, ROW, {"WIID": "2"}], build_queue_item,
                          project_root=acme_env, load_env_file=False,
                          settings={"queue_name": "TEST_FAKE"}, queue_factory=lambda config: queue)
    assert code == 0
    assert [i.reference for i in queue.added] == ["ACME-123456", "ACME-2"]   # repeated WIID skipped
