"""Qt-free mapping from queue state to what the activity bar shows."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from ..core.job_queue import Job
from ..core.models import RUNNING_STATUSES, JobStatus


@dataclass
class ActivityState:
    tone: str  # idle | busy | ok | error
    total: int = 0
    finished: int = 0
    failed: int = 0
    cancelled: int = 0
    running: int = 0
    pending: int = 0
    fraction: float = 0.0
    current_name: str = ""
    current_op: str | None = None  # op key, for translation by the view
    current_status: str = ""
    indeterminate: bool = False  # the running job cannot report measurable progress
    log_tail: list[str] = field(default_factory=list)


def build_activity_state(summary: dict, jobs: Iterable[Job], tail: int = 60) -> ActivityState:
    jobs = list(jobs)
    running = [j for j in jobs if j.status in RUNNING_STATUSES]
    st = ActivityState(
        tone="idle",
        total=int(summary["total"]), finished=int(summary["finished"]), failed=int(summary["failed"]),
        cancelled=int(summary["cancelled"]), running=int(summary["running"]), pending=int(summary["pending"]),
        fraction=float(summary["fraction"]),
    )
    focus = running[0] if running else None
    if focus is None and jobs:  # nothing running: show the latest finished job's log
        focus = next((j for j in reversed(jobs) if j.log or j.error), None)
    if focus is not None:
        st.current_name = focus.spec.display_name
        st.current_op = focus.current_op
        st.current_status = focus.status.value
        st.indeterminate = focus.status in RUNNING_STATUSES and focus.progress is None
        st.log_tail = list(focus.log[-tail:])
    if st.running or st.pending:
        st.tone = "busy"
    elif st.total:
        st.tone = "error" if st.failed else "ok"
    return st
