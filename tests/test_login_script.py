"""login_whatsapp.py: uses the profile from .env and the library's login helper (no browser)."""
import contextlib

import login_whatsapp


def test_login_script_uses_the_profile_from_env(monkeypatch, tmp_path):
    import whatsapp_utils.AbreWhatsApp as module
    calls = []
    monkeypatch.setattr(login_whatsapp, "set_project_root", lambda path: None)
    monkeypatch.setattr(login_whatsapp, "load_env_file", lambda: None)
    monkeypatch.setattr(login_whatsapp, "whatsapp_settings",
                        lambda: {"user_data_dir": tmp_path / "WhatsApp", "profile_directory": "Profile"})
    monkeypatch.setattr(login_whatsapp, "sync_playwright", lambda: contextlib.nullcontext("pw"))
    monkeypatch.setattr(module, "login_whatsapp", lambda playwright, **kwargs: calls.append((playwright, kwargs)))
    monkeypatch.delenv("WHATSAPP_LOGIN_TIMEOUT_SECONDS", raising=False)

    assert login_whatsapp.main() == 0
    assert calls == [("pw", {"user_data_dir": tmp_path / "WhatsApp", "nome_pasta_perfil": "Profile",
                             "timeout_login_seg": 300})]


def test_login_script_returns_1_when_nobody_scans(monkeypatch, tmp_path):
    import whatsapp_utils.AbreWhatsApp as module

    def timeout(playwright, **kwargs):
        raise TimeoutError("Nobody logged in")

    monkeypatch.setattr(login_whatsapp, "set_project_root", lambda path: None)
    monkeypatch.setattr(login_whatsapp, "load_env_file", lambda: None)
    monkeypatch.setattr(login_whatsapp, "whatsapp_settings",
                        lambda: {"user_data_dir": tmp_path, "profile_directory": "Profile"})
    monkeypatch.setattr(login_whatsapp, "sync_playwright", lambda: contextlib.nullcontext("pw"))
    monkeypatch.setattr(module, "login_whatsapp", timeout)
    assert login_whatsapp.main() == 1
