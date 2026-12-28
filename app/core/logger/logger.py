# PocketPay-Server/app/core/logger/logger.py

import logging

from logging.handlers import RotatingFileHandler

from .config import LoggerConfig
from .formatters import DefaultFormatter



class AppLogger:
    def __init__(self, config: LoggerConfig | None = None):
        self.config = config or LoggerConfig()

        self.logger = logging.getLogger(self.config.name)
        self.logger.setLevel(self.config.level)
        self.logger.propagate = False

        if not self.logger.handlers:
            self._setup()

    def _setup(self):
        config = self.config
        config.log_dir.mkdir(parents=True, exist_ok=True)

        formatter = DefaultFormatter.create()

        if config.console_enabled:
            console = logging.StreamHandler()
            console.setLevel(config.console_level)
            console.setFormatter(formatter)
            self.logger.addHandler(console)

        if config.file_enabled:
            file_handler = RotatingFileHandler(
                config.log_dir / "app.log",
                maxBytes=config.max_bytes,
                backupCount=config.backup_count,
                encoding="utf-8",
            )
            file_handler.setLevel(config.file_level)
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

        if config.error_file_enabled:
            error_handler = RotatingFileHandler(
                config.log_dir / "error.log",
                maxBytes=config.max_bytes,
                backupCount=config.backup_count,
                encoding="utf-8",
            )
            error_handler.setLevel(config.error_level)
            error_handler.setFormatter(formatter)
            self.logger.addHandler(error_handler)

    def debug(self, message, *args, **kwargs):
        self.logger.debug(message, *args, **kwargs)

    def info(self, message, *args, **kwargs):
        self.logger.info(message, *args, **kwargs)

    def warning(self, message, *args, **kwargs):
        self.logger.warning(message, *args, **kwargs)

    def error(self, message, *args, **kwargs):
        self.logger.error(message, *args, **kwargs)

    def critical(self, message, *args, **kwargs):
        self.logger.critical(message, *args, **kwargs)

    def exception(self, message, *args, **kwargs):
        self.logger.exception(message, *args, **kwargs)


app_logger = AppLogger()