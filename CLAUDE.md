# WhatsApp Sender

Robot built from the `python_rpa_framework` template (v2): the engine is the `python_framework_core` library (package `framework_core`).
Sends WhatsApp messages from the queue `WhatsApp_Sender`. See README.md for the files and the error table.
**Performer only, no Dispatcher:** other robots queue messages with `whatsapp_sender_client` (the contract).
`tools/demo_dispatcher.py` is a demo that fills a TEST_ queue, not this robot's input.

## Rules

- **Never send real WhatsApp messages from tests or checks**, and never run against the real queue
  while developing. Tests use fakes (`tests/conftest.py`: `fake_whatsapp`, `fake_init`).
- **A message that may have been sent is never retried**: a send that was submitted but not confirmed
  raises `SendNotConfirmed` (a Business Exception). Keep it that way unless the user decides otherwise.
- **whatsapp_utils** (repo `python_whatsapp_utils`, >= 0.2.0) does all browser work, including opening
  WhatsApp (`abrir_whatsapp(..., user_data_dir=...)`). `whatsapp.py` only passes the settings and maps the
  library's `BusinessRuleException` classes. WhatsApp changes go to the library, not to this robot.
- **WhatsApp profile:** one shared folder outside every project (`WHATSAPP_USER_DATA_DIR`, default
  `../RPA_Profiles/WhatsApp`). Never copy it, never open it from two programs; login with `login_whatsapp.py`.
- **The message format lives only in `whatsapp_sender_client`** (repo `python_whatsapp_sender_client`):
  `process.py` reads items with `WhatsAppMessage.from_payload`. Never hand-parse the payload here; a format
  change is a new contract version in that library (and stays readable for old items).
- **Never commit** `.env`, `Resources/` (logged-in WhatsApp profile), `logs/`, `screenshots/`.
- Settings through `robot_settings.py` / framework_core helpers; every setting also in `.env.example`.
- Logging with `logging.getLogger(__name__)`, never `print`. Everything in English.

## Tests

`pytest` (fakes only, ~1 s).
