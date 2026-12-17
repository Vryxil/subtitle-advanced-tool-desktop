"""Filesystem locations (XDG base directories)."""

from __future__ import annotations

import os
from pathlib import Path

from .. import APP_ID


def _xdg(var: str, fallback: str) -> Path:
    value = os.environ.get(var, "")
    base = Path(value) if value and os.path.isabs(value) else Path.home() / fallback
    return base / APP_ID


def config_dir() -> Path:
    """User configuration (settings.json, profiles.json)."""
    return _xdg("XDG_CONFIG_HOME", ".config")


def state_dir() -> Path:
    """User state (logs, job history)."""
    return _xdg("XDG_STATE_HOME", ".local/state")


def default_output_dir() -> Path:
    """Same default destination as the original command-line tool."""
    return Path.home() / "Subtitle-Advanced-Tool"


def resources_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "resources"


def icons_dir() -> Path:
    return resources_dir() / "icons"


def expand_dir(value: str | os.PathLike | None) -> Path | None:
    if value is None or str(value).strip() == "":
        return None
    return Path(os.path.expanduser(str(value))).absolute()
