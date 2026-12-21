"""
WhatsApp Sender, Performer: sends the messages in the queue (QUEUE_NAME in .env).
Run:  python main.py      Exit code: 0 = Successful, 1 = Faulted.
"""
import sys
from pathlib import Path

from framework_core import run_performer

from end_process import end_process
from init_all_applications import init_all_applications
from process import process

if __name__ == "__main__":
    sys.exit(run_performer(
        init_all_applications, process, end_process,
        project_root=Path(__file__).resolve().parent,
    ))
