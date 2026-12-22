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


def test_open_whatsapp_uses_the_library_with_the_profile_from_env(monkeypatch, tmp_path):
    import whatsapp_utils.AbreWhatsApp as module
    calls = []

    def fake_abrir_whatsapp(playwright, **kwargs):
        calls.append(kwargs)
        return "context", "page"

    monkeypatch.setattr(module, "abrir_whatsapp", fake_abrir_whatsapp)
    (tmp_path / "Profile").mkdir()
    result = whatsapp.open_whatsapp("pw", user_data_dir=tmp_path, profile_directory="Profile",
                                    timeout_seconds=60, browser_timeout_seconds=30)
    assert result == ("context", "page")
    assert calls == [{"nome_pasta_perfil": "Profile", "timeout_global_seg": 60,
                      "timeout_navegador_seg": 30, "user_data_dir": tmp_path}]


def test_whatsapp_disconnected_is_a_business_exception(monkeypatch, tmp_path):
    import whatsapp_utils.AbreWhatsApp as module
    monkeypatch.setattr(module, "abrir_whatsapp", raising(UtilsBusinessRuleException("WhatsApp web desconectado")))
    (tmp_path / "Profile").mkdir()
    with pytest.raises(whatsapp.WhatsAppDisconnected, match="scan the QR code"):
        whatsapp.open_whatsapp("pw", user_data_dir=tmp_path, profile_directory="Profile")
    assert issubclass(whatsapp.WhatsAppDisconnected, BusinessRuleException)


def test_missing_profile_stops_before_opening_the_browser(monkeypatch, tmp_path):
    """A missing folder would make Edge create an empty profile (QR code = 'lost session')."""
    import whatsapp_utils.AbreWhatsApp as module
    monkeypatch.setattr(module, "abrir_whatsapp", raising(AssertionError("browser must not open")))
    with pytest.raises(whatsapp.WhatsAppProfileNotFound, match="login_whatsapp.py"):
        whatsapp.open_whatsapp("pw", user_data_dir=tmp_path / "RPA_Profiles" / "WhatsApp",
                               profile_directory="WhatsAppWeb_Profile")
    assert not (tmp_path / "RPA_Profiles").exists()


def test_library_has_the_login_helper():
    from whatsapp_utils.AbreWhatsApp import login_whatsapp  # noqa: F401  (whatsapp_utils >= 0.2.0)


def test_library_accepts_the_profile_folder():
    """The library version installed must have the user_data_dir parameter (whatsapp_utils >= 0.2.0)."""
    import inspect
    from whatsapp_utils.AbreWhatsApp import abrir_whatsapp
    assert "user_data_dir" in inspect.signature(abrir_whatsapp).parameters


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
