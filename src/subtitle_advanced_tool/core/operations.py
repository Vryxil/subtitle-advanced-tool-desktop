"""Operation registry and per-input compatibility rules.

Only the operations kept from the original tool exist here. S-fix and Fix
Punctuation are intentionally absent: any profile or request naming them is
rejected by :func:`validate_ops`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from ..localization.translations import Msg

OP_EXTRACT = "extract"
OP_CONVERT = "convert"
OP_PURIFY = "purify"
OP_STYLES = "styles"
OP_SDH = "sdh"

ALL_OPS = (OP_EXTRACT, OP_CONVERT, OP_PURIFY, OP_STYLES, OP_SDH)
PROCESSING_OPS = (OP_PURIFY, OP_STYLES, OP_SDH)
MAX_OPS = 24

SUBTITLE_EXTENSIONS = (".srt", ".vtt", ".ssa", ".ass")  # as handled by the original
VIDEO_EXTENSIONS = (".mkv",)


class InputKind(str, Enum):
    MKV = "mkv"
    SUBTITLE = "subtitle"
    UNSUPPORTED = "unsupported"


def classify_path(path: Path | str) -> InputKind:
    ext = Path(path).suffix.lower()
    if ext in VIDEO_EXTENSIONS:
        return InputKind.MKV
    if ext in SUBTITLE_EXTENSIONS:
        return InputKind.SUBTITLE
    return InputKind.UNSUPPORTED


def validate_ops(ops: object) -> list[str]:
    """Return *ops* as a clean list or raise ValueError (never executes anything)."""
    if not isinstance(ops, (list, tuple)):
        raise ValueError("operations must be a list")
    if len(ops) > MAX_OPS:
        raise ValueError("too many operations")
    for op in ops:
        if not isinstance(op, str) or op not in ALL_OPS:
            raise ValueError(f"unknown operation: {op!r}")
    return list(ops)


@dataclass
class Resolution:
    ops: list[str]
    issues: list[Msg] = field(default_factory=list)
    notes: list[Msg] = field(default_factory=list)

    @property
    def compatible(self) -> bool:
        return not self.issues


def resolve_ops_for_input(kind: InputKind, ops: list[str], ext: str = "") -> Resolution:
    """Effective operations for one input, plus why it may be incompatible.

    * MKV: needs ``extract`` as the first step.
    * Subtitle: ``extract`` is skipped (nothing to extract); ``convert`` is
      skipped for files that already are ASS.
    """
    ext = ext.lower()
    if kind is InputKind.UNSUPPORTED:
        return Resolution([], [Msg("issue.unsupported_file")])
    if not ops:
        return Resolution([], [Msg("issue.no_operations")])
    if kind is InputKind.MKV:
        issues: list[Msg] = []
        if OP_EXTRACT not in ops:
            issues.append(Msg("issue.needs_extract"))
        elif ops[0] != OP_EXTRACT or ops.count(OP_EXTRACT) > 1:
            issues.append(Msg("issue.extract_first"))
        return Resolution(list(ops), issues)
    eff = [o for o in ops if o != OP_EXTRACT]
    notes: list[Msg] = []
    if len(eff) != len(ops):
        notes.append(Msg("note.extract_skipped"))
    if ext == ".ass" and OP_CONVERT in eff:
        eff = [o for o in eff if o != OP_CONVERT]
        notes.append(Msg("note.convert_skipped"))
    if not eff:
        return Resolution([], [Msg("issue.nothing_to_do")], notes)
    return Resolution(eff, [], notes)
