"""This robot's own settings (.env), read with framework_core's helpers. All listed in .env.example."""
from framework_core import env_bool, env_int, env_optional, resolve_path


def whatsapp_settings() -> dict:
    return {
        # Edge "User Data" folder and profile inside it (keeps the WhatsApp login).
        # Relative paths are relative to the robot's folder. Default: the shared profile next to
        # the project folders (never inside a project: it would be copied or committed with it).
        "user_data_dir": resolve_path(env_optional("WHATSAPP_USER_DATA_DIR", "../RPA_Profiles/WhatsApp")).resolve(),
        "profile_directory": env_optional("WHATSAPP_PROFILE_DIRECTORY", "WhatsAppWeb_Profile"),
        "open_timeout_seconds": env_int("WHATSAPP_OPEN_TIMEOUT_SECONDS", default=600, minimum=30),
        "chat_open_timeout_seconds": env_int("CHAT_OPEN_TIMEOUT_SECONDS", default=30, minimum=5),
        "send_timeout_seconds": env_int("DEFAULT_SEND_TIMEOUT_SECONDS", default=90, minimum=5),
    }


def report_settings() -> dict:
    return {
        # Chat that receives the end-of-run report; empty = no report
        "chat": env_optional("REPORT_CHAT"),
        # Also send it when the run processed nothing and had no errors
        "when_empty": env_bool("REPORT_WHEN_EMPTY", default=False),
    }
