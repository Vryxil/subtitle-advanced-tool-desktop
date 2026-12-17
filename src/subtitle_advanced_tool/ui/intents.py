"""Qt-free decisions of the UI: where dropped files go and what the quick actions do."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..core.batch_manager import scan_inputs
from ..core.operations import OP_PURIFY, OP_SDH, OP_STYLES, OP_CONVERT, InputKind, classify_path


@dataclass
class RouteDecision:
    target: str | None  # "extract" | "process" | "batch" | None (nothing usable)
    paths: list[Path] = field(default_factory=list)
    unsupported: int = 0
    counts: dict[str, int] = field(default_factory=dict)


def route_paths(paths: list[Path], recursive: bool = False, descending_numbers: bool = False) -> RouteDecision:
    """Scan dropped files/folders and pick the tool that fits them.

    only MKV -> extract; only subtitles -> process; a mix -> batch; nothing -> None.
    """
    found = scan_inputs(paths, recursive, descending_numbers)
    kinds = [classify_path(p) for p in found.files]
    n_mkv = sum(k is InputKind.MKV for k in kinds)
    n_sub = sum(k is InputKind.SUBTITLE for k in kinds)
    if n_mkv and n_sub:
        target = "batch"
    elif n_mkv:
        target = "extract"
    elif n_sub:
        target = "process"
    else:
        target = None
    return RouteDecision(target, found.files, len(found.skipped), {"mkv": n_mkv, "subtitle": n_sub})


@dataclass(frozen=True)
class QuickAction:
    key: str
    title_key: str
    text_key: str
    icon: str
    target: str  # page to open
    ops: tuple[str, ...] = ()  # pipeline preloaded on that page (same order as the matching seed profile)


QUICK_ACTIONS = (
    QuickAction("extract", "quick.extract", "quick.extract_text", "extract", "extract"),
    QuickAction("sdh", "quick.sdh", "quick.sdh_text", "eraser", "process", (OP_SDH,)),
    QuickAction("anime", "quick.anime", "quick.anime_text", "sparkles", "process", (OP_PURIFY, OP_STYLES, OP_SDH)),
    QuickAction("convert", "quick.convert", "quick.convert_text", "convert", "process", (OP_CONVERT,)),
)
