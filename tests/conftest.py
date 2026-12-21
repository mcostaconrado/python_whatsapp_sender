"""
WhatsApp Sender tests. Fakes only: they never open WhatsApp, send a message, read the .env
or touch a queue.
"""
import os

import pytest

ROBOT_VARS = (
    "QUEUE_NAME", "PROCESS_NAME", "LOG_TO_DATABASE", "LOG_DIR", "SCREENSHOT_DIR",
    "WHATSAPP_USER_DATA_DIR", "WHATSAPP_PROFILE_DIRECTORY", "WHATSAPP_OPEN_TIMEOUT_SECONDS",
    "CHAT_OPEN_TIMEOUT_SECONDS", "DEFAULT_SEND_TIMEOUT_SECONDS", "REPORT_CHAT", "REPORT_WHEN_EMPTY",
    "ACME_URL", "ACME_EMAIL", "ACME_PASSWORD", "ACME_CHAT_NAME", "ACME_ATTACHMENT",
)


@pytest.fixture(autouse=True)
def isolated_env(tmp_path, monkeypatch):
    """No machine settings, no database; the robot's folder is a temporary one."""
    import framework_core.settings as settings
    for key in list(os.environ):
        if key.startswith("SQL_") or key in ROBOT_VARS:
            monkeypatch.delenv(key)
    monkeypatch.setenv("LOG_TO_DATABASE", "false")
    monkeypatch.setattr(settings, "_project_root", tmp_path)
    yield tmp_path


@pytest.fixture
def fake_whatsapp(monkeypatch):
    """Replaces open_chat / send_message. Returns the recorded calls; set .fail_* to simulate errors."""
    import whatsapp

    class Recorder:
        def __init__(self):
            self.opened, self.sent = [], []
            self.fail_open = None     # exception raised by open_chat...
            self.fail_open_times = 0  # ...this many times (-1 = always)
            self.fail_send = None     # exception raised by send_message (always)

        def open_chat(self, page, chat_name, timeout_seconds):
            if self.fail_open is not None and self.fail_open_times != 0:
                self.fail_open_times -= 1
                raise self.fail_open
            self.opened.append(chat_name)

        def send_message(self, page, text, attachments, timeout_seconds):
            if self.fail_send is not None:
                raise self.fail_send
            self.sent.append((self.opened[-1], text, list(attachments), timeout_seconds))

    recorder = Recorder()
    monkeypatch.setattr(whatsapp, "open_chat", recorder.open_chat)
    monkeypatch.setattr(whatsapp, "send_message", recorder.send_message)
    return recorder


def fake_init(config, apps):
    """init_all_applications without a browser: registers a fake WhatsApp session."""
    from framework_core import SystemSession

    class Closable:
        def close(self):
            pass

        def screenshot(self, path, timeout):
            pass

    config["whatsapp"] = {"chat_open_timeout_seconds": 30, "send_timeout_seconds": 90}
    apps.systems["whatsapp"] = SystemSession(Closable(), Closable())
