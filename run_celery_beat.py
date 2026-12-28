# PocketPay-Server/run_celery_beat.py

import subprocess
import sys

from pathlib import Path



BASE_DIR = Path(__file__).resolve().parent

command = [
    sys.executable,
    "-m",
    "celery",
    "-A",
    "automation.celery_app:celery_app",
    "beat",
    "--loglevel=info",
]

subprocess.run(
    command,
    cwd=BASE_DIR,
    check=True
)