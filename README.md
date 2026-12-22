# WhatsApp Sender (v2)

Robot that sends WhatsApp messages (text and/or attachments) taken from a work queue, built on
`framework_core` (ReFramework-style engine) and `python_rpa_core` (queue and logs on Azure SQL).
Migrated from `Python_WhatsApp_Sender` (v1, engine copied inside the project).

| File | Role |
|---|---|
| `main.py` | Performer: `run_performer(...)` (nothing to change) |
| `init_all_applications.py` | opens WhatsApp Web (persistent Edge profile) |
| `process.py` | validates the item and sends one message |
| `end_process.py` | logs the run summary; optionally sends a report to `REPORT_CHAT` |
| `whatsapp.py` | Thin wrappers around `whatsapp_utils` (open WhatsApp, open chat, send): pass the settings and map its errors |
| `dispatcher.py` | demo dispatcher: one message per UiPath ACME work item |
| `robot_settings.py` | this robot's `.env` settings |
| `login_whatsapp.py` | one-time WhatsApp Web login (scan the QR code) for the robot's profile |

## Queue item payload

```json
{"chat_name": "Team or +55 11 91234-5678", "message_text": "Hello", "attachments": ["C:/files/a.pdf"], "timeout": 90}
```

Items queued by v1 (`nome_conversa`, `mensagem_texto`, `anexos`) are still accepted.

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
4. `python main.py`. Dispatcher demo: fill in the `ACME_*` settings, then `python dispatcher.py`.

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
