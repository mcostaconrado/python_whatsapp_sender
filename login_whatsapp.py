"""
One-time WhatsApp Web login for the robot's profile (WHATSAPP_USER_DATA_DIR in .env).

Run:  python login_whatsapp.py
Edge opens on WhatsApp Web: scan the QR code with the phone (WhatsApp > Linked devices >
Link a device). When the chat list appears, the script waits a few seconds and closes the
browser normally, so the session is saved. Run it again only if WhatsApp logs out.

Don't run it while a robot is using the same profile.
"""
import logging
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from framework_core import env_int, load_env_file, set_project_root
from robot_settings import whatsapp_settings

log = logging.getLogger(__name__)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    set_project_root(Path(__file__).resolve().parent)
    load_env_file()
    settings = whatsapp_settings()
    timeout_seconds = env_int("WHATSAPP_LOGIN_TIMEOUT_SECONDS", default=300, minimum=30)

    from whatsapp_utils.AbreWhatsApp import login_whatsapp

    log.info("Profile: '%s' in %s", settings["profile_directory"], settings["user_data_dir"])
    try:
        with sync_playwright() as playwright:
            login_whatsapp(
                playwright,
                user_data_dir=settings["user_data_dir"],
                nome_pasta_perfil=settings["profile_directory"],
                timeout_login_seg=timeout_seconds,
            )
    except Exception:
        log.exception("Login failed")
        return 1
    log.info("Done. The robot can now use this profile.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
