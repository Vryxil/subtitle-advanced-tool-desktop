"""Persistent application settings (JSON in the user's config directory)."""

from __future__ import annotations

import json
import os
import tempfile
import threading
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any, Callable

from ..utils.logging import get_logger
from ..utils.paths import config_dir, default_output_dir

log = get_logger("settings")

LANGUAGE_CHOICES = ("auto", "es", "en")
THEME_CHOICES = ("dark", "light")
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


@dataclass
class Settings:
    language: str = "auto"
    theme: str = "dark"
    output_dir: str = ""  # "" -> ~/Subtitle-Advanced-Tool (as the original)
    temp_dir: str = ""  # "" -> system temporary directory
    recursive_scan: bool = False
    legacy_sort_order: bool = False  # highest episode first, like the CLI
    keep_temp_on_failure: bool = False
    parallel_jobs: int = 2
    notifications: bool = True
    confirm_exit_while_busy: bool = True
    log_level: str = "INFO"

    def effective_output_dir(self) -> Path:
        return Path(os.path.expanduser(self.output_dir)) if self.output_dir.strip() else default_output_dir()

    def effective_temp_dir(self) -> Path | None:
        return Path(os.path.expanduser(self.temp_dir)) if self.temp_dir.strip() else None


def _coerce(cur: Settings, key: str, value: Any) -> Any:
    default = getattr(cur, key)
    if isinstance(default, bool):
        if not isinstance(value, bool):
            raise ValueError(key)
        return value
    if isinstance(default, int):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(key)
        return value
    if not isinstance(value, str) or "\x00" in value:
        raise ValueError(key)
    return value


def validate_settings(s: Settings) -> Settings:
    if s.language not in LANGUAGE_CHOICES:
        s.language = "auto"
    if s.theme not in THEME_CHOICES:
        s.theme = "dark"
    if s.log_level not in LOG_LEVELS:
        s.log_level = "INFO"
    s.parallel_jobs = min(4, max(1, s.parallel_jobs))
    return s


class SettingsStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (config_dir() / "settings.json")
        self.settings = Settings()
        self._lock = threading.Lock()
        self._listeners: list[Callable[[Settings], None]] = []

    def load(self) -> Settings:
        s = Settings()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("settings root must be an object")
            for f in fields(Settings):
                if f.name in data:
                    try:
                        setattr(s, f.name, _coerce(s, f.name, data[f.name]))
                    except ValueError:
                        log.warning("settings_invalid_value key=%s", f.name)
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            log.warning("settings_unreadable error=%s", exc)
        self.settings = validate_settings(s)
        return self.settings

    def save(self) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".settings-", suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(asdict(self.settings), fh, indent=2, ensure_ascii=False)
                os.replace(tmp, self.path)
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
        for cb in list(self._listeners):
            cb(self.settings)

    def update(self, **changes: Any) -> None:
        for key, value in changes.items():
            setattr(self.settings, key, _coerce(self.settings, key, value))
        validate_settings(self.settings)
        self.save()

    def add_listener(self, cb: Callable[[Settings], None]) -> None:
        self._listeners.append(cb)
