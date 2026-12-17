"""Shared data models: job statuses, job specification, progress reporter."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Protocol


class JobStatus(str, Enum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    EXTRACTING = "extracting"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


TERMINAL_STATUSES = frozenset({JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED})
RUNNING_STATUSES = frozenset({JobStatus.ANALYZING, JobStatus.EXTRACTING, JobStatus.PROCESSING})


@dataclass
class JobSpec:
    """Everything needed to run one pipeline for one input (and one track)."""

    source: Path
    ops: list[str]
    output_dir: Path
    output_name: str | None = None  # requested name; extension is fixed up at the end
    track_id: int | None = None  # MKV only
    track_codec: str = ""  # MKV only, codec id known at planning time
    track_label: str = ""  # display only
    episode: str | None = None

    @property
    def display_name(self) -> str:
        return f"{self.source.name} [{self.track_label}]" if self.track_label else self.source.name


class Reporter(Protocol):
    def status(self, status: JobStatus, op: str | None = None) -> None: ...
    def progress(self, done: int, total: int, indeterminate: bool) -> None: ...
    def log(self, line: str) -> None: ...


class NullReporter:
    def status(self, status: JobStatus, op: str | None = None) -> None:
        pass

    def progress(self, done: int, total: int, indeterminate: bool) -> None:
        pass

    def log(self, line: str) -> None:
        pass


@dataclass
class PipelineResult:
    output: Path
    lines: list[str] = field(default_factory=list)
