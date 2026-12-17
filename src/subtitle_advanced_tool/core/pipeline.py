"""Run one job: working copy -> sequential operations -> validation -> output.

Guarantees
----------
* The original MKV / subtitle is only ever *read*. Subtitle files are copied
  into a private temporary directory and every step writes a new temporary
  file, the output of one step being the input of the next. (MKV files are
  opened read-only by ffmpeg; copying multi-GB videos would be wasteful.)
* The final file is published with a no-clobber commit, so no existing file is
  overwritten, ever.
* The temporary directory is always removed (also on failure or cancellation).
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path

from ..utils.logging import get_logger, log_event
from ..utils.validation import is_safe_filename
from .episode_detection import extension_for_codec, is_image_extension, suggest_output_name
from .errors import CancelledError, SatError
from .extraction import extract_track, probe_tracks
from .file_manager import OutputWriter, Workspace, finalize_name
from .models import JobSpec, JobStatus, NullReporter, PipelineResult, Reporter
from .operations import (
    InputKind,
    OP_CONVERT,
    OP_EXTRACT,
    PROCESSING_OPS,
    classify_path,
)
from .subtitle_processing import apply_operation, convert_to_ass
from .tools import Toolbox

log = get_logger("pipeline")


@dataclass
class PipelineContext:
    toolbox: Toolbox
    writer: OutputWriter
    temp_root: Path | None = None
    keep_temp_on_failure: bool = False


def expected_extension(spec: JobSpec) -> str:
    """Extension the output will have, derivable before running anything."""
    kind = classify_path(spec.source)
    rest = [o for o in spec.ops if o != OP_EXTRACT]
    converts = any(o == OP_CONVERT or o in PROCESSING_OPS for o in rest)
    if kind is InputKind.MKV:
        ext = extension_for_codec(spec.track_codec) if spec.track_codec else ".srt"
        return ".ass" if converts and not is_image_extension(ext) else ext
    return ".ass" if rest else spec.source.suffix.lower()


def default_output_name(spec: JobSpec) -> str:
    ext = expected_extension(spec)
    if classify_path(spec.source) is InputKind.MKV:
        return finalize_name(suggest_output_name(spec.source.name, spec.track_codec, spec.episode), ext)
    return finalize_name(spec.source.stem, ext)


def _check_cancel(cancel: threading.Event) -> None:
    if cancel.is_set():
        raise CancelledError()


def _validate_output(path: Path) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise SatError("err.validation_failed", f"{path.name} is missing or empty")
    if path.suffix.lower() == ".ass":
        head = path.read_text(encoding="utf-8-sig", errors="replace")
        if "[events]" not in head.lower():
            raise SatError("err.validation_failed", f"{path.name} has no [Events] section")


def run_pipeline(
    spec: JobSpec,
    ctx: PipelineContext,
    reporter: Reporter | None = None,
    cancel: threading.Event | None = None,
) -> PipelineResult:
    reporter = reporter or NullReporter()
    cancel = cancel or threading.Event()
    lines: list[str] = []

    def note(line: str) -> None:
        lines.append(line)
        reporter.log(line)

    reporter.status(JobStatus.ANALYZING)
    source = Path(spec.source)
    kind = classify_path(source)
    log_event(log, 20, "job_start", source=source, ops=",".join(spec.ops))
    if kind is InputKind.UNSUPPORTED:
        raise SatError("issue.unsupported_file", file=source.name)
    if not source.is_file():
        raise SatError("err.source_missing", str(source), file=source.name)
    if not spec.ops:
        raise SatError("issue.no_operations")
    if spec.output_name is not None and not is_safe_filename(spec.output_name):
        raise SatError("err.bad_filename", spec.output_name, name=spec.output_name)

    track_ext = ""
    if kind is InputKind.MKV:
        if spec.ops[0] != OP_EXTRACT:
            raise SatError("issue.needs_extract")
        if spec.track_id is None:
            raise SatError("err.no_track_selected", file=source.name)
        tracks = probe_tracks(ctx.toolbox, source, cancel)
        track = next((t for t in tracks if t.id == spec.track_id), None)
        if track is None:
            raise SatError("err.track_not_found", file=source.name, track=spec.track_id)
        track_ext = track.extension
        note(f"analyze: track {track.label}")

    remaining = [o for o in spec.ops if o != OP_EXTRACT] if kind is InputKind.MKV else list(spec.ops)
    total = len(spec.ops)
    done = 0
    reporter.progress(done, total, False)

    with Workspace(ctx.temp_root, ctx.keep_temp_on_failure) as ws:
        _check_cancel(cancel)
        if kind is InputKind.MKV:
            reporter.status(JobStatus.EXTRACTING, OP_EXTRACT)
            reporter.progress(done, total, True)  # ffmpeg gives no measurable progress
            cur = ws.file(f"extracted{track_ext}")
            extract_track(ctx.toolbox, source, spec.track_id, cur, cancel)  # type: ignore[arg-type]
            done += 1
            note(f"extract: track {spec.track_id} -> {track_ext}")
            reporter.progress(done, total, False)
        else:
            cur = ws.copy_in(source, f"input{source.suffix.lower()}")
            note("working copy created")

        step = 0
        for op in remaining:
            _check_cancel(cancel)
            step += 1
            reporter.status(JobStatus.PROCESSING, op)
            if op == OP_CONVERT:
                if is_image_extension(cur.suffix):
                    raise SatError("err.image_subtitle", file=source.name)
                nxt = ws.file(f"step{step}.ass")
                reporter.progress(done, total, True)
                convert_to_ass(ctx.toolbox, cur, nxt, cancel)
                note("convert: -> .ass" if cur.suffix.lower() != ".ass" else "convert: already ASS")
                cur = nxt
            else:
                if is_image_extension(cur.suffix):
                    raise SatError("err.image_subtitle", file=source.name)
                if cur.suffix.lower() != ".ass":  # chained processing needs ASS
                    nxt = ws.file(f"step{step}-auto.ass")
                    reporter.progress(done, total, True)
                    convert_to_ass(ctx.toolbox, cur, nxt, cancel)
                    note("convert (automatic): -> .ass")
                    cur = nxt
                nxt = ws.file(f"step{step}.ass")
                res = apply_operation(op, cur, nxt)
                note(f"{op}: {res.events_before} -> {res.events_after} events")
                cur = nxt
            done += 1
            reporter.progress(done, total, False)

        _check_cancel(cancel)
        _validate_output(cur)
        name = finalize_name(spec.output_name or default_output_name(spec), cur.suffix)
        if not is_safe_filename(name):
            raise SatError("err.bad_filename", name, name=name)
        final = ctx.writer.commit(cur, Path(spec.output_dir) / name)
        note(f"output: {final}")

    log_event(log, 20, "job_done", source=source, output=final)
    return PipelineResult(final, lines)
