"""Runtime translation (Spanish / English) kept apart from application logic.

Visible strings live in ``es.json`` / ``en.json``. Backend code never builds
user-facing text: it raises/returns :class:`Msg` (key + params) and the GUI
translates it, so errors, statuses and notifications follow the language.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping

SUPPORTED_LANGUAGES = ("es", "en")
DEFAULT_LANGUAGE = "en"
_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Msg:
    """A translatable message: translation key plus format parameters."""

    key: str
    params: Mapping[str, Any] = field(default_factory=dict)

    def text(self) -> str:
        return translator.t(self.key, **dict(self.params))

    def __str__(self) -> str:  # pragma: no cover - convenience
        return self.text()


def detect_system_language(env: Mapping[str, str] | None = None) -> str:
    """Same rules as the original script's ``detect_lang``.

    ``UI_LANG`` (es|en) wins; otherwise Spanish if LC_ALL / LC_MESSAGES / LANG
    (first one that is set) is ``es`` or ``es_*``; English for anything else.
    """
    env = os.environ if env is None else env
    forced = (env.get("UI_LANG") or "").lower()
    if forced in SUPPORTED_LANGUAGES:
        return forced
    value = (env.get("LC_ALL") or env.get("LC_MESSAGES") or env.get("LANG") or "").lower()
    if value == "es" or value.startswith("es_"):
        return "es"
    return DEFAULT_LANGUAGE


def resolve_language(setting: str, env: Mapping[str, str] | None = None) -> str:
    return setting if setting in SUPPORTED_LANGUAGES else detect_system_language(env)


class Translator:
    def __init__(self) -> None:
        self._tables: dict[str, dict[str, str]] = {}
        self._lang = DEFAULT_LANGUAGE
        self._listeners: list[Callable[[str], None]] = []

    def _table(self, lang: str) -> dict[str, str]:
        if lang not in self._tables:
            with (_DIR / f"{lang}.json").open(encoding="utf-8") as fh:
                self._tables[lang] = json.load(fh)
        return self._tables[lang]

    @property
    def language(self) -> str:
        return self._lang

    def set_language(self, lang: str) -> None:
        lang = lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
        changed = lang != self._lang
        self._lang = lang
        if changed:
            for cb in list(self._listeners):
                cb(lang)

    def add_listener(self, callback: Callable[[str], None]) -> None:
        self._listeners.append(callback)

    def has(self, key: str, lang: str | None = None) -> bool:
        return key in self._table(lang or self._lang)

    def t(self, key: str, **params: Any) -> str:
        text = self._table(self._lang).get(key)
        if text is None:
            text = self._table(DEFAULT_LANGUAGE).get(key, key)
        if params:
            try:
                return text.format(**params)
            except (KeyError, IndexError, ValueError):
                return text
        return text


translator = Translator()


def tr(key: str, **params: Any) -> str:
    return translator.t(key, **params)
