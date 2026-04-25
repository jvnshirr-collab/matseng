"""
Structured logger for MatSEng.
Wraps Python's standard logging with keyword-argument support.
"""
import logging
import sys
from typing import Any

import config


def _setup_root_logger() -> None:
    level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-8s %(name)s — %(message)s")
    )
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(level)


_setup_root_logger()

# LogRecord reserved fields — never use these as kwargs
_RESERVED = frozenset({
    "name", "msg", "args", "levelname", "levelno", "pathname",
    "filename", "module", "exc_info", "exc_text", "stack_info",
    "lineno", "funcName", "created", "msecs", "relativeCreated",
    "thread", "threadName", "processName", "process", "message",
    "level",
})


class _StructuredLogger:
    """
    Thin wrapper around a stdlib Logger that accepts extra keyword
    arguments for structured context without clashing with LogRecord
    reserved fields.
    """

    def __init__(self, name: str):
        self._log = logging.getLogger(name)

    def _emit(self, log_level: int, msg: str, **kwargs: Any) -> None:
        safe_extra: dict[str, Any] = {}
        for k, v in kwargs.items():
            key = k if k not in _RESERVED else f"_{k}"
            safe_extra[key] = v
        self._log.log(log_level, msg, extra=safe_extra if safe_extra else None)

    def debug(self, msg: str, **kwargs: Any) -> None:
        self._emit(logging.DEBUG, msg, **kwargs)

    def info(self, msg: str, **kwargs: Any) -> None:
        self._emit(logging.INFO, msg, **kwargs)

    def warning(self, msg: str, **kwargs: Any) -> None:
        self._emit(logging.WARNING, msg, **kwargs)

    def error(self, msg: str, **kwargs: Any) -> None:
        self._emit(logging.ERROR, msg, **kwargs)

    def critical(self, msg: str, **kwargs: Any) -> None:
        self._emit(logging.CRITICAL, msg, **kwargs)


def get_logger(name: str) -> _StructuredLogger:
    return _StructuredLogger(name)
