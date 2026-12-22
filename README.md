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
| WhatsApp Web disconnected (QR code) | INIT error | run ends (exit code 1); scan the QR code in the robot's profile |

## Setup

1. `pip install -r requirements-dev.txt` (or `requirements-local.txt` when working on the libraries).
2. `copy .env.example .env` and fill in `SQL_*`. `WHATSAPP_USER_DATA_DIR` can point to the v1 Sender's
   `Resources` folder to reuse its login (only one program can use the profile at a time).
3. `python main.py`. Dispatcher demo: fill in the `ACME_*` settings, then `python dispatcher.py`.

## Tests

`pytest`: fakes only. The tests never open WhatsApp, send a message, read `.env` or touch a queue.
