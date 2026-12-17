"""Backend exceptions. They carry a translatable key, never prose."""

from __future__ import annotations

from typing import Any

from ..localization.translations import Msg


class SatError(Exception):
    """A user-reportable failure. ``detail`` holds raw technical output."""

    def __init__(self, key: str, detail: str = "", **params: Any) -> None:
        super().__init__(key)
        self.msg = Msg(key, params)
        self.detail = detail

    def __str__(self) -> str:
        return f"{self.msg.key} {dict(self.msg.params)} {self.detail}".strip()


class CancelledError(Exception):
    """The job was cancelled by the user."""


class DependencyMissingError(SatError):
    def __init__(self, name: str) -> None:
        super().__init__("err.missing_tool", name=name)
        self.name = name
