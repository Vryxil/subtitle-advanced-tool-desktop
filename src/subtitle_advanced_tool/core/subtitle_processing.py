"""One processing step at a time: ASS conversion and the cleaning operations."""

from __future__ import annotations

import shutil
import threading
from dataclasses import dataclass
from pathlib import Path

from ..utils.logging import get_logger, log_event
from .ass_engine import EngineResult, process_ass_file
from .errors import SatError
from .operations import OP_PURIFY, OP_SDH, OP_STYLES
from .tools import Toolbox

log = get_logger("processing")

_FLAGS = {
    OP_PURIFY: dict(do_purify=True),
    OP_STYLES: dict(do_styles=True),
    OP_SDH: dict(do_sdh=True),
}


def convert_to_ass(toolbox: Toolbox, src: Path, dst: Path, cancel: threading.Event | None = None) -> None:
    """``ffmpeg -y -i SRC DST -loglevel error``. The source is never deleted."""
    if src.suffix.lower() == ".ass":
        shutil.copyfile(src, dst)  # nothing to convert
        return
    ffmpeg = toolbox.require_ffmpeg()
    result = toolbox.run([ffmpeg, "-y", "-i", str(src), str(dst), "-loglevel", "error"], cancel)
    if result.returncode != 0:
        raise SatError("err.convert_failed", result.stderr or result.stdout, file=src.name)
    if not dst.is_file() or dst.stat().st_size == 0:
        raise SatError("err.convert_failed", "ffmpeg wrote no output", file=src.name)


def apply_operation(op: str, src: Path, dst: Path) -> EngineResult:
    """Run a cleaning operation (``src`` -> ``dst``); raises SatError on failure."""
    res = process_ass_file(src, dst, **_FLAGS[op])
    log_event(log, 20, "engine_step", op=op, code=res.code, before=res.events_before, after=res.events_after)
    if res.ok:
        return res
    key = {"load_error": "err.load_failed", "empty": "err.empty_result", "save_error": "err.save_failed"}.get(
        res.code, "err.processing_failed"
    )
    raise SatError(key, res.detail, op=op)


@dataclass
class PreviewRow:
    op: str
    before: int
    after: int


def preview_operations(ass_file: Path, ops: list[str], scratch: Path) -> list[PreviewRow]:
    """Dry run on temporary copies: how many events each step keeps."""
    rows: list[PreviewRow] = []
    cur = Path(ass_file)
    for i, op in enumerate(ops):
        if op not in _FLAGS:
            continue
        nxt = Path(scratch) / f"preview{i}.ass"
        res = apply_operation(op, cur, nxt)
        rows.append(PreviewRow(op, res.events_before, res.events_after))
        cur = nxt
    return rows


def preview_pipeline(toolbox: Toolbox, path: Path, ops: list[str], temp_root: Path | None = None) -> list[PreviewRow]:
    """Dry run of the cleaning steps in *ops* on a temporary copy of *path*."""
    from .file_manager import Workspace

    steps = [o for o in ops if o in _FLAGS]
    with Workspace(temp_root) as ws:
        cur = ws.copy_in(path, f"input{path.suffix.lower()}")
        if cur.suffix.lower() != ".ass":
            conv = ws.file("preview-input.ass")
            convert_to_ass(toolbox, cur, conv)
            cur = conv
        return preview_operations(cur, steps, ws.path)  # type: ignore[arg-type]
