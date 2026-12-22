# WhatsApp Sender

Robot that sends WhatsApp messages (text and/or attachments) taken from a work queue, built on
`python_framework_core` (ReFramework-style engine, package `framework_core`) and `python_rpa_core` (queue and logs on Azure SQL).
Replaces the first Sender (v1, engine copied inside the project; retired 2026-12-22).

**A Performer-only service: it has no Dispatcher.** Other robots queue the messages with the
`whatsapp_sender_client` library (the message contract; the Python equivalent of the UiPath WhatsApp Helper).

```
Robots that queue messages --> whatsapp_sender_client --> queue WHATSAPP_QUEUE (SQL)
WhatsApp Sender: reads the queue with whatsapp_sender_client, sends with whatsapp_utils (WhatsApp Web)
```

A broken WhatsApp selector is fixed in `whatsapp_utils` and only the Sender is updated: the contract,
and the robots that use it, do not change.

| File | Role |
|---|---|
| `main.py` | Performer: `run_performer(...)` (nothing to change) |
| `init_all_applications.py` | opens WhatsApp Web (persistent Edge profile) |
| `process.py` | validates the item and sends one message |
| `end_process.py` | logs the run summary; optionally sends a report to `REPORT_CHAT` |
| `whatsapp.py` | Thin wrappers around `whatsapp_utils` (open WhatsApp, open chat, send): pass the settings and map its errors |
| `tools/demo_dispatcher.py` | **demo only**: queues one test message per UiPath ACME work item |
| `robot_settings.py` | this robot's `.env` settings |
| `login_whatsapp.py` | one-time WhatsApp Web login (scan the QR code) for the robot's profile |

## How other robots send a message

```python
from whatsapp_sender_client import WhatsAppMessage, queue_message

message = WhatsAppMessage(chat_name="Team X", text="Report ready", attachments=[r"\\server\share\report.pdf"])
queue_message(message, reference="REPORTS-2026-12-22", queue_name=env_required("WHATSAPP_QUEUE_NAME"))
```

- **reference**: unique in the queue; use a prefix per robot (`LAUDOS-12345`). The same reference is never
  queued twice (`queue_message` returns False).
- **attachments**: paths the Sender's machine can read. Robots on other machines must use a shared folder.
- **priority**: lower = sent first. **timeout_seconds**: optional; default `DEFAULT_SEND_TIMEOUT_SECONDS`.
- Robot tests check what they queued with `framework_core.testing.FakeQueue` (`queue_message(..., queue=fake)`).

The payload format (contract version 1) is defined only in `whatsapp_sender_client`; items queued by the
v1 Sender (Portuguese keys) are still read.

## Errors

| Situation | Kind | Result |
|---|---|---|
| No chat name, nothing to send, attachment missing, invalid timeout | Business | Failed, no retry |
| No access to the chat | Business | Failed, no retry |
| Message submitted but not confirmed in time | Business (`SendNotConfirmed`) | Failed, **no retry** (a retry could send it twice): check the chat |
| Chat did not open in time, page errors before sending | System | screenshot, WhatsApp reopened, retried by the queue |
| WhatsApp profile folder not found | INIT error | run ends (exit code 1) before opening the browser; run `python login_whatsapp.py` |
| WhatsApp Web disconnected (QR code) | INIT error | run ends (exit code 1); run `python login_whatsapp.py` |

## Setup

1. `pip install -r requirements-dev.txt` (or `requirements-local.txt` when working on the libraries).
2. `copy .env.example .env` and fill in `SQL_*`.
3. **WhatsApp login, once:** `python login_whatsapp.py`, scan the QR code with the phone
   (WhatsApp > Linked devices > Link a device) and wait until the script closes the browser.
4. `python main.py`. To fill a TEST_ queue with sample messages: fill in the `ACME_*` settings, then
   `python tools/demo_dispatcher.py`.

## WhatsApp profile (keeping the session)

- The profile lives in **one folder outside every project**: `WHATSAPP_USER_DATA_DIR`, default
  `../RPA_Profiles/WhatsApp` (i.e. `Python_Projects/RPA_Profiles/WhatsApp`). Never inside a project folder:
  it would be copied with the project or committed.
- **Never copy a profile folder.** Two copies of the same session make WhatsApp log the device out.
- **One program at a time** uses the profile: never two robots together, and don't open it in Edge by hand
  while a robot runs.
- The browser is always closed normally by the robot; a force-killed browser may lose the session.
- The profile only works for the Windows user that created it (Edge encrypts it with that user's keys).
- If the robot stops with "disconnected", run `python login_whatsapp.py` again.

## Tests

`pytest`: fakes only. The tests never open WhatsApp, send a message, read `.env` or touch a queue.
