"""dispatcher.py: one queue item per ACME work item (no browser; get_source_data is not run)."""
import pytest

from dispatcher import build_queue_item, format_message
from framework_core.testing import FakeQueue
from framework_core import run_dispatcher

ROW = {"WIID": "123456", "Description": "Check invoice", "Status": "Open"}


@pytest.fixture
def acme_env(monkeypatch):
    monkeypatch.setenv("ACME_CHAT_NAME", "Team")


def test_build_queue_item(acme_env):
    payload, reference, priority = build_queue_item(ROW)
    assert reference == "123456" and priority == 1
    assert payload == {"chat_name": "Team", "attachments": [],
                       "message_text": "WIID: 123456\nDescription: Check invoice\nStatus: Open"}


def test_attachment_from_settings(acme_env, monkeypatch):
    monkeypatch.setenv("ACME_ATTACHMENT", "files/report.pdf")
    assert build_queue_item(ROW)[0]["attachments"] == ["files/report.pdf"]


def test_row_without_wiid_is_refused(acme_env):
    with pytest.raises(ValueError, match="WIID"):
        build_queue_item({"Description": "x"})


def test_chat_name_is_required():
    with pytest.raises(ValueError, match="ACME_CHAT_NAME"):
        build_queue_item(ROW)


def test_format_message():
    assert format_message({"a": 1, "b": "x"}) == "a: 1\nb: x"


def test_dispatcher_run_with_fake_source(acme_env, tmp_path):
    queue = FakeQueue()
    code = run_dispatcher(lambda config: [ROW, ROW, {"WIID": "2"}], build_queue_item,
                          project_root=tmp_path, load_env_file=False,
                          settings={"queue_name": "TEST_FAKE"}, queue_factory=lambda config: queue)
    assert code == 0
    assert [i.reference for i in queue.added] == ["123456", "2"]   # repeated WIID skipped
