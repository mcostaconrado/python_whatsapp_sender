"""
DEMO ONLY: fills the queue with sample messages, to test the Sender. It is NOT this robot's input.

The WhatsApp Sender has no Dispatcher of its own: other robots queue their messages with
whatsapp_sender_client (see the README). This demo plays such a robot: it reads the work items of
the UiPath ACME test site and queues one message per work item.

Run (from the robot folder):  python tools/demo_dispatcher.py
Settings (.env): QUEUE_NAME (use a TEST_ queue), ACME_URL, ACME_EMAIL, ACME_PASSWORD,
ACME_CHAT_NAME, ACME_ATTACHMENT (optional).
"""
import logging
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from framework_core import env_optional, env_required, project_root, run_dispatcher
from whatsapp_sender_client import WhatsAppMessage

log = logging.getLogger(__name__)

PAGE_TIMEOUT_MS = 30_000
ROBOT_FOLDER = Path(__file__).resolve().parent.parent


def get_source_data(config: dict) -> list[dict]:
    """Logs in to ACME and returns the work items table as rows ({column header: value})."""
    url = env_optional("ACME_URL", "https://acme-test.uipath.com/work-items")
    email, password = env_required("ACME_EMAIL"), env_required("ACME_PASSWORD")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=False)
        try:
            page = browser.new_page()
            page.goto(url, timeout=PAGE_TIMEOUT_MS, wait_until="domcontentloaded")
            page.get_by_role("textbox", name="Email:").fill(email)
            page.get_by_role("textbox", name="Password:").fill(password)
            page.get_by_role("button", name="Login").click()

            table = page.locator("table.table")
            table.wait_for(timeout=PAGE_TIMEOUT_MS)
            headers = [th.inner_text().strip() for th in table.locator("tbody tr th").all()]
            rows = [
                dict(zip(headers, [td.inner_text().strip() for td in row.locator("td").all()]))
                for row in table.locator("tbody tr").filter(has=page.locator("td")).all()
            ]
        finally:
            browser.close()
    log.info("ACME work items read: %d", len(rows))
    return rows


def format_message(row: dict) -> str:
    return "\n".join(f"{key}: {value}" for key, value in row.items())


def build_queue_item(row: dict) -> tuple[dict, str, int]:
    """One message per ACME work item, built with the contract; "ACME-<WIID>" is the unique reference."""
    wiid = str(row.get("WIID") or "").strip()
    if not wiid:
        raise ValueError("Work item without WIID")
    attachment = env_optional("ACME_ATTACHMENT")
    message = WhatsAppMessage(
        chat_name=env_required("ACME_CHAT_NAME"),
        text=format_message(row),
        attachments=[attachment] if attachment else [],
    )
    return message.to_payload(base_dir=project_root()), f"ACME-{wiid}", 1


if __name__ == "__main__":
    sys.exit(run_dispatcher(get_source_data, build_queue_item, project_root=ROBOT_FOLDER))
