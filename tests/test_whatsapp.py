"""whatsapp.py: errors from whatsapp_utils become the right kind of exception (no browser)."""
import pytest
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

import whatsapp
from framework_core import BusinessRuleException


class UtilsBusinessRuleException(Exception):
    """Stands for the BusinessRuleException class each whatsapp_utils module defines."""


UtilsBusinessRuleException.__name__ = "BusinessRuleException"


def raising(error):
    def fn(*args, **kwargs):
        raise error
    return fn


def test_no_access_to_chat_is_a_business_exception(monkeypatch):
    import whatsapp_utils.AbreConversa as module
    monkeypatch.setattr(module, "abrir_conversa", raising(UtilsBusinessRuleException("sem acesso")))
    with pytest.raises(BusinessRuleException, match="No access to the chat 'Team'"):
        whatsapp.open_chat(page=None, chat_name="Team", timeout_seconds=1)


def test_chat_open_timeout_stays_a_system_exception(monkeypatch):
    import whatsapp_utils.AbreConversa as module
    monkeypatch.setattr(module, "abrir_conversa", raising(TimeoutError("Timeout na abertura")))
    with pytest.raises(TimeoutError) as error:
        whatsapp.open_chat(page=None, chat_name="Team", timeout_seconds=1)
    assert not isinstance(error.value, BusinessRuleException)


def test_send_not_confirmed_is_never_retried(monkeypatch):
    """The message was submitted: retrying could send it twice."""
    import whatsapp_utils.EnviaMensagem as module
    monkeypatch.setattr(module, "enviar_mensagem", raising(TimeoutError("Envio não pôde ser confirmado")))
    with pytest.raises(whatsapp.SendNotConfirmed, match="check the chat before resending"):
        whatsapp.send_message(page=None, text="Hi", attachments=[], timeout_seconds=90)
    assert issubclass(whatsapp.SendNotConfirmed, BusinessRuleException)


def test_error_before_submitting_stays_a_system_exception(monkeypatch):
    """Playwright's own timeouts (e.g. the attach button not found) happen before sending: safe to retry."""
    import whatsapp_utils.EnviaMensagem as module
    monkeypatch.setattr(module, "enviar_mensagem", raising(PlaywrightTimeoutError("click timeout")))
    with pytest.raises(PlaywrightTimeoutError):
        whatsapp.send_message(page=None, text="Hi", attachments=[], timeout_seconds=90)


def test_playwright_timeout_is_not_python_timeout():
    """send_message relies on this: only enviar_mensagem's final check raises the built-in TimeoutError."""
    assert not issubclass(PlaywrightTimeoutError, TimeoutError)
