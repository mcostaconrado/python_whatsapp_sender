"""process.py: payload validation and the calls to WhatsApp (fakes only)."""
import pytest

from conftest import fake_init
from framework_core import AppContext, BusinessRuleException
from framework_core.testing import make_item
from process import process, read_message


@pytest.fixture
def attachment(tmp_path):
    path = tmp_path / "report.pdf"
    path.write_bytes(b"%PDF fake")
    return path


def test_english_keys(attachment):
    message = read_message({"chat_name": " Team ", "message_text": "Hi", "attachments": [str(attachment)],
                            "timeout": "60"})
    assert message.chat_name == "Team" and message.text == "Hi"
    assert message.attachments == [str(attachment)] and message.send_timeout_seconds == 60


def test_v1_portuguese_keys_still_accepted():
    """Items already queued by the v1 Sender."""
    message = read_message({"nome_conversa": "Team", "mensagem_texto": "Oi", "anexos": [], "timeout": 90})
    assert (message.chat_name, message.text, message.attachments) == ("Team", "Oi", [])


def test_relative_attachment_is_relative_to_the_robot_folder(isolated_env):
    (isolated_env / "files").mkdir()
    (isolated_env / "files" / "a.txt").write_text("x")
    message = read_message({"chat_name": "Team", "attachments": "files/a.txt"})
    assert message.attachments == [str(isolated_env / "files" / "a.txt")]


def test_default_timeout():
    assert read_message({"chat_name": "T", "message_text": "x"}, default_timeout=45).send_timeout_seconds == 45


@pytest.mark.parametrize("payload, error", [
    ({"message_text": "Hi"}, "Chat name not specified"),
    ({"chat_name": "  ", "message_text": "Hi"}, "Chat name not specified"),
    ({"chat_name": "Team"}, "Nothing to send"),
    ({"chat_name": "Team", "message_text": "   "}, "Nothing to send"),
    ({"chat_name": "Team", "attachments": ["C:/does/not/exist.pdf"]}, "not found"),
    ({"chat_name": "Team", "message_text": "Hi", "timeout": "abc"}, "Invalid timeout"),
    ({"chat_name": "Team", "message_text": "Hi", "timeout": 0}, "Invalid timeout"),
])
def test_invalid_items_are_business_exceptions(payload, error):
    with pytest.raises(BusinessRuleException, match=error):
        read_message(payload)


def test_process_opens_the_chat_and_sends(fake_whatsapp, attachment):
    apps, config = AppContext(), {}
    fake_init(config, apps)
    process(make_item({"chat_name": "Team", "message_text": "Hi", "attachments": [str(attachment)]}),
            config, apps)
    assert fake_whatsapp.opened == ["Team"]
    assert fake_whatsapp.sent == [("Team", "Hi", [str(attachment)], 90)]


def test_invalid_item_never_touches_whatsapp(fake_whatsapp):
    apps, config = AppContext(), {}
    fake_init(config, apps)
    with pytest.raises(BusinessRuleException):
        process(make_item({"chat_name": "Team"}), config, apps)
    assert fake_whatsapp.opened == [] and fake_whatsapp.sent == []
