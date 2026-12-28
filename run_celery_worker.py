# PocketPay-Server/run_celery_worker.py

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
    "worker",
    "--loglevel=info",
    "-Q",
    "default,notifications,payments,maintenance",
]

subprocess.run(
    command,
    cwd=BASE_DIR,
    check=True
)