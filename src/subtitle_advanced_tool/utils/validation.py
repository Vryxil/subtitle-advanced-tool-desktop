"""Small validation helpers shared by the backend and the GUI."""

from __future__ import annotations

import re

MAX_FILENAME_BYTES = 255
_LANG_RE = re.compile(r"^(und|[a-z]{2,3}(-[A-Za-z0-9]{2,8})*)$")


def is_safe_filename(name: str) -> bool:
    """True when *name* is a plain file name (no directories, no NUL)."""
    if not name or name in {".", ".."}:
        return False
    if "/" in name or "\\" in name or "\x00" in name:
        return False
    if len(name.encode("utf-8", "surrogateescape")) > MAX_FILENAME_BYTES:
        return False
    return name.strip() != ""


def parse_language_list(text: str) -> list[str]:
    """'eng, spa;jpn' -> ['eng', 'spa', 'jpn'] (invalid entries dropped)."""
    out: list[str] = []
    for part in re.split(r"[,;\s]+", text or ""):
        part = part.strip().lower()
        if part and _LANG_RE.match(part) and part not in out:
            out.append(part)
    return out
