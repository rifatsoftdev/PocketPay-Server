
import logging


class DefaultFormatter:
    @staticmethod
    def create():
        return logging.Formatter(
            "%(levelname)s: "
            "%(asctime)s | "
            "%(name)s | "
            "%(filename)s:%(lineno)d | "
            "%(message)s"
        )
