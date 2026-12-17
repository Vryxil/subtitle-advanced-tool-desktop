"""Batch planning: input scanning, global / individual configuration, job specs."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable

from ..localization.translations import Msg
from ..utils.paths import expand_dir
from ..utils.validation import parse_language_list
from .episode_detection import is_image_extension, suggest_output_name
from .errors import SatError
from .extraction import SubtitleTrack
from .file_manager import finalize_name, unique_path
from .models import JobSpec
from .natural_sort import natural_sorted
from .operations import (
    InputKind,
    OP_CONVERT,
    PROCESSING_OPS,
    SUBTITLE_EXTENSIONS,
    VIDEO_EXTENSIONS,
    classify_path,
    resolve_ops_for_input,
    validate_ops,
)
from .pipeline import default_output_name, expected_extension

SAME_AS_SOURCE = "@source"
SUPPORTED_EXTENSIONS = VIDEO_EXTENSIONS + SUBTITLE_EXTENSIONS

ProbeFn = Callable[[Path], list[SubtitleTrack]]


class ConfigMode(str, Enum):
    GLOBAL = "global"
    INDIVIDUAL = "individual"


SELECTOR_MODES = ("first", "all", "language")


@dataclass
class TrackSelector:
    """Which subtitle tracks of an MKV are extracted when none were picked by hand."""

    mode: str = "first"
    languages: list[str] = field(default_factory=list)

    def select(self, tracks: list[SubtitleTrack]) -> list[SubtitleTrack]:
        if self.mode == "all":
            return list(tracks)
        if self.mode == "language":
            wanted = {l.lower() for l in self.languages}
            return [t for t in tracks if t.language.lower() in wanted]
        return tracks[:1]

    def to_dict(self) -> dict:
        return {"mode": self.mode, "languages": list(self.languages)}

    @classmethod
    def from_dict(cls, data: object) -> "TrackSelector":
        if not isinstance(data, dict):
            raise ValueError("track selector must be an object")
        mode = data.get("mode", "first")
        if mode not in SELECTOR_MODES:
            raise ValueError(f"invalid track selector mode: {mode!r}")
        langs = data.get("languages", [])
        if isinstance(langs, str):
            langs = parse_language_list(langs)
        if not isinstance(langs, list) or not all(isinstance(x, str) for x in langs):
            raise ValueError("languages must be a list of strings")
        clean = parse_language_list(",".join(langs))
        if mode == "language" and not clean:
            raise ValueError("language mode needs at least one language code")
        return cls(mode, clean)


@dataclass
class BatchItem:
    path: Path
    ops: list[str] | None = None  # individual mode only
    selector: TrackSelector | None = None
    track_ids: list[int] | None = None  # tracks picked by hand (overrides selector)
    track_names: dict[int, str] = field(default_factory=dict)
    episode: str | None = None
    output_name: str | None = None  # subtitle inputs

    @property
    def kind(self) -> InputKind:
        return classify_path(self.path)


@dataclass
class BatchPlan:
    mode: ConfigMode = ConfigMode.GLOBAL
    global_ops: list[str] = field(default_factory=list)
    global_selector: TrackSelector = field(default_factory=TrackSelector)
    output_dir: str = ""  # "" = default folder, "@source", or a path
    items: list[BatchItem] = field(default_factory=list)

    def ops_for(self, item: BatchItem) -> list[str]:
        if self.mode is ConfigMode.INDIVIDUAL:
            return list(item.ops or [])
        return list(self.global_ops)

    def selector_for(self, item: BatchItem) -> TrackSelector:
        if self.mode is ConfigMode.INDIVIDUAL and item.selector is not None:
            return item.selector
        return self.global_selector


@dataclass
class ScanResult:
    files: list[Path]
    skipped: list[Path]


def scan_inputs(paths: list[Path | str], recursive: bool = False, descending_numbers: bool = False) -> ScanResult:
    """Expand files / folders into supported inputs, naturally sorted, no duplicates."""
    found: dict[Path, None] = {}
    skipped: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            it = p.rglob("*") if recursive else p.iterdir()
            for child in it:
                if child.name.startswith(".") or not child.is_file():
                    continue
                if child.suffix.lower() in SUPPORTED_EXTENSIONS:
                    found.setdefault(child.absolute(), None)
        elif p.is_file():
            if p.suffix.lower() in SUPPORTED_EXTENSIONS:
                found.setdefault(p.absolute(), None)
            else:
                skipped.append(p)
        else:
            skipped.append(p)
    ordered = natural_sorted(found, key=str, descending_numbers=descending_numbers)
    return ScanResult(ordered, skipped)


def resolve_output_dir(value: str, source: Path, default_dir: Path) -> Path:
    if value == SAME_AS_SOURCE:
        return source.absolute().parent
    return expand_dir(value) or default_dir


@dataclass
class Skipped:
    path: Path
    issues: list[Msg]


@dataclass
class FailedAtPlanning:
    spec: JobSpec
    error: Msg
    detail: str = ""


@dataclass
class BuildResult:
    specs: list[JobSpec] = field(default_factory=list)
    skipped: list[Skipped] = field(default_factory=list)
    failed: list[FailedAtPlanning] = field(default_factory=list)
    notes: dict[Path, list[Msg]] = field(default_factory=dict)


def suggest_track_names(
    source: Path, tracks: list[SubtitleTrack], episode: str | None = None,
    custom: dict[int, str] | None = None,
) -> dict[int, str]:
    """Output name per track id. One track: ``<episode|stem><ext>`` (legacy rule).
    Several tracks of the same file get ``<base>.<lang><ext>`` so they differ."""
    custom = custom or {}
    names: dict[int, str] = {}
    for t in tracks:
        if custom.get(t.id):
            names[t.id] = custom[t.id]
            continue
        base = Path(suggest_output_name(source.name, t.codec_id, episode))
        names[t.id] = f"{base.stem}.{t.language}{base.suffix}" if len(tracks) > 1 else base.name
    return names


def assign_unique_names(specs: list[JobSpec]) -> None:
    """Fix every output name now so duplicates inside the batch (and files that
    already exist) get ``name (2).ext`` deterministically, in list order."""
    taken: set[Path] = set()
    for spec in specs:
        name = finalize_name(spec.output_name or default_output_name(spec), expected_extension(spec))
        path = unique_path(spec.output_dir / name, taken)
        taken.add(path)
        spec.output_name = path.name


def build_jobs(plan: BatchPlan, probe: ProbeFn, default_dir: Path) -> BuildResult:
    """Turn a plan into job specs (one job per input, per extracted track)."""
    result = BuildResult()
    for item in plan.items:
        ops = validate_ops(plan.ops_for(item))
        kind = item.kind
        res = resolve_ops_for_input(kind, ops, item.path.suffix)
        if res.notes:
            result.notes[item.path] = res.notes
        if not res.compatible:
            result.skipped.append(Skipped(item.path, res.issues))
            continue
        out_dir = resolve_output_dir(plan.output_dir, item.path, default_dir)

        if kind is InputKind.SUBTITLE:
            result.specs.append(
                JobSpec(item.path, res.ops, out_dir, output_name=item.output_name, episode=item.episode)
            )
            continue

        # MKV: find the tracks to extract
        base = JobSpec(item.path, res.ops, out_dir)
        try:
            tracks = probe(item.path)
        except SatError as exc:
            result.failed.append(FailedAtPlanning(base, exc.msg, exc.detail))
            continue
        if not tracks:
            result.failed.append(FailedAtPlanning(base, Msg("err.no_subtitles", {"file": item.path.name})))
            continue
        if item.track_ids:
            chosen = [t for t in tracks if t.id in item.track_ids]
        else:
            chosen = plan.selector_for(item).select(tracks)
        if not chosen:
            result.failed.append(FailedAtPlanning(base, Msg("err.no_matching_track", {"file": item.path.name})))
            continue
        follow_up = any(o == OP_CONVERT or o in PROCESSING_OPS for o in res.ops[1:])
        names = suggest_track_names(item.path, chosen, item.episode, item.track_names)
        for t in chosen:
            if follow_up and is_image_extension(t.extension):
                result.skipped.append(Skipped(item.path, [Msg("issue.image_track", {"track": t.id})]))
                continue
            result.specs.append(
                JobSpec(
                    item.path, res.ops, out_dir, output_name=names[t.id], track_id=t.id,
                    track_codec=t.codec_id, track_label=f"#{t.id} {t.language}", episode=item.episode,
                )
            )
    assign_unique_names(result.specs)
    return result
