"""Equivalent to InitAllApplications.xaml: opens WhatsApp Web."""
import logging

from playwright.sync_api import sync_playwright

from framework_core import AppContext, SystemSession
from robot_settings import whatsapp_settings
from whatsapp import open_whatsapp

log = logging.getLogger(__name__)

SYSTEM = "whatsapp"


def init_all_applications(config: dict, apps: AppContext) -> None:
    settings = whatsapp_settings()
    config["whatsapp"] = settings  # process() reads the time limits from here
    log.info("[InitAllApplications] Opening WhatsApp Web (profile '%s' in %s)...",
             settings["profile_directory"], settings["user_data_dir"])

    apps.playwright = sync_playwright().start()
    context, page = open_whatsapp(
        apps.playwright,
        user_data_dir=settings["user_data_dir"],
        profile_directory=settings["profile_directory"],
        timeout_seconds=settings["open_timeout_seconds"],
    )
    apps.systems[SYSTEM] = SystemSession(context, page)
