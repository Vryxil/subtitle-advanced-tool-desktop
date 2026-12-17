"""Builds the application stylesheet from token values + the QSS files in
``resources/styles`` (one file per area, loaded in this order)."""

from __future__ import annotations

from functools import lru_cache

from ..utils.paths import resources_dir
from .styles.tokens import METRICS, palette, pick_font

QSS_FILES = ("base.qss", "sidebar.qss", "controls.qss", "tables.qss", "components.qss")


@lru_cache(maxsize=None)
def _read(name: str) -> str:
    return (resources_dir() / "styles" / name).read_text(encoding="utf-8")


def stylesheet(theme: str = "dark", font_family: str = "sans-serif") -> str:
    values = {**METRICS, **palette(theme), "font": font_family}
    out = "\n".join(_read(f) for f in QSS_FILES)
    for key in sorted(values, key=len, reverse=True):  # longest first: @violet_h before @violet
        out = out.replace("@" + key, values[key])
    return out


def detect_font(available: list[str] | None = None) -> str:
    if available is None:
        try:
            from PySide6.QtGui import QFontDatabase

            available = list(QFontDatabase.families())
        except Exception:  # no Qt / no font database: keep the platform default
            available = []
    return pick_font(available)
