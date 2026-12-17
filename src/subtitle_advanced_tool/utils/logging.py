"""Structured logging: ``event key=value ...`` lines, file + in-memory ring."""

from __future__ import annotations

import collections
import logging
import logging.handlers
import threading
from pathlib import Path
from typing import Any

from .paths import state_dir

LOGGER_NAME = "sat"
_LOCK = threading.Lock()
_MEMORY: "MemoryLogHandler | None" = None


class MemoryLogHandler(logging.Handler):
    """Keeps the latest records so the GUI can show them without reading a file."""

    def __init__(self, capacity: int = 3000) -> None:
        super().__init__()
        self._lines: collections.deque[str] = collections.deque(maxlen=capacity)
        self.setFormatter(_formatter())

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._lines.append(self.format(record))
        except Exception:  # pragma: no cover - logging must never raise
            pass

    def lines(self) -> list[str]:
        return list(self._lines)


def _formatter() -> logging.Formatter:
    return logging.Formatter("%(asctime)s %(levelname)-7s %(name)s %(message)s")


def get_logger(name: str = "") -> logging.Logger:
    return logging.getLogger(f"{LOGGER_NAME}.{name}" if name else LOGGER_NAME)


def log_event(logger: logging.Logger, level: int, event: str, **fields: Any) -> None:
    """Emit ``event key=value`` (values with spaces are quoted)."""
    parts = [event]
    for key, value in fields.items():
        text = str(value)
        if not text or any(c.isspace() for c in text) or "=" in text:
            text = '"' + text.replace('"', "'").replace("\n", " ") + '"'
        parts.append(f"{key}={text}")
    logger.log(level, " ".join(parts))


def log_file_path() -> Path:
    return state_dir() / "subtitle-advanced-tool.log"


def setup_logging(level: str = "INFO", log_to_file: bool = True) -> logging.Logger:
    """Configure the ``sat`` logger. Safe to call repeatedly (reconfigures)."""
    global _MEMORY
    logger = logging.getLogger(LOGGER_NAME)
    with _LOCK:
        for handler in list(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
        logger.setLevel(getattr(logging, str(level).upper(), logging.INFO))
        logger.propagate = False
        _MEMORY = MemoryLogHandler()
        logger.addHandler(_MEMORY)
        if log_to_file:
            try:
                path = log_file_path()
                path.parent.mkdir(parents=True, exist_ok=True)
                fh = logging.handlers.RotatingFileHandler(
                    path, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
                )
                fh.setFormatter(_formatter())
                logger.addHandler(fh)
            except OSError as exc:  # unwritable state dir: keep running
                logger.addHandler(logging.NullHandler())
                logger.warning("log_file_unavailable error=%s", exc)
    return logger


def memory_lines() -> list[str]:
    return _MEMORY.lines() if _MEMORY else []
