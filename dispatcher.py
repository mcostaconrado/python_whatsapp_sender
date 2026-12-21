"""
WhatsApp Sender, Dispatcher (demo): reads the work items of the UiPath ACME test site and queues one
WhatsApp message per work item. Port of the v1 tests/dispatcher_acme.py, with the login in .env.

Run:  python dispatcher.py
Settings (.env): ACME_URL, ACME_EMAIL, ACME_PASSWORD, ACME_CHAT_NAME, ACME_ATTACHMENT (optional).
A real robot replaces get_source_data with its own source (Excel, database, API...).
"""
import logging
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from framework_core import env_optional, env_required, run_dispatcher

log = logging.getLogger(__name__)

PAGE_TIMEOUT_MS = 30_000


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
    """One message per ACME work item; the WIID is the unique reference."""
    reference = str(row.get("WIID") or "").strip()
    if not reference:
        raise ValueError("Work item without WIID")
    attachment = env_optional("ACME_ATTACHMENT")
    payload = {
        "chat_name": env_required("ACME_CHAT_NAME"),
        "message_text": format_message(row),
        "attachments": [attachment] if attachment else [],
    }
    return payload, reference, 1


if __name__ == "__main__":
    sys.exit(run_dispatcher(get_source_data, build_queue_item,
                            project_root=Path(__file__).resolve().parent))
