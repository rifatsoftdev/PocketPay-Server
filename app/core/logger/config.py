# PocketPay-Server/app/core/logger/config.py

import logging

from dataclasses import dataclass
from pathlib import Path

from app.constants import ENV



@dataclass
class LoggerConfig:
    name: str = "app"
    log_dir: Path = Path(ENV.SERVER_LOG_DIR)

    level: int = logging.DEBUG
    console_level: int = logging.INFO
    file_level: int = logging.DEBUG
    error_level: int = logging.ERROR

    max_bytes: int = 5 * 1024 * 1024
    backup_count: int = 3

    console_enabled: bool = True
    file_enabled: bool = True
    error_file_enabled: bool = True
