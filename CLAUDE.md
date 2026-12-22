# WhatsApp Sender (v2)

Robot built from the `python_rpa_framework` template (v2): the engine is the `framework_core` library.
Sends WhatsApp messages from the queue `WhatsApp_Sender`. See README.md for the files and the error table.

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
- **Never commit** `.env`, `Resources/` (logged-in WhatsApp profile), `logs/`, `screenshots/`.
- Settings through `robot_settings.py` / framework_core helpers; every setting also in `.env.example`.
- Logging with `logging.getLogger(__name__)`, never `print`. Everything in English.

## Tests

`pytest` (fakes only, ~1 s).
