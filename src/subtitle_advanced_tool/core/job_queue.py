"""Thread-based job queue with validated status transitions.

The queue is Qt-free (so it is unit-testable); the GUI listens through
``add_listener`` and a Qt bridge re-emits events on the GUI thread.
A failing job never stops the others, and a job is only ``COMPLETED`` when its
pipeline returned an output file.
"""

from __future__ import annotations

import itertools
import queue
import threading
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from ..localization.translations import Msg
from ..utils.logging import get_logger, log_event
from .errors import CancelledError, SatError
from .models import (
    RUNNING_STATUSES,
    TERMINAL_STATUSES,
    JobSpec,
    JobStatus,
    PipelineResult,
    Reporter,
)

log = get_logger("queue")

S = JobStatus
ALLOWED_TRANSITIONS: dict[JobStatus, frozenset[JobStatus]] = {
    S.PENDING: frozenset({S.ANALYZING, S.CANCELLED, S.FAILED}),
    S.ANALYZING: frozenset({S.EXTRACTING, S.PROCESSING, S.COMPLETED, S.FAILED, S.CANCELLED}),
    S.EXTRACTING: frozenset({S.PROCESSING, S.COMPLETED, S.FAILED, S.CANCELLED}),
    S.PROCESSING: frozenset({S.EXTRACTING, S.COMPLETED, S.FAILED, S.CANCELLED}),
    S.COMPLETED: frozenset(),
    S.FAILED: frozenset({S.PENDING}),
    S.CANCELLED: frozenset({S.PENDING}),
}

RunFn = Callable[[JobSpec, Reporter, threading.Event], PipelineResult]
Listener = Callable[[str, "Job"], None]


class InvalidTransition(Exception):
    pass


@dataclass
class Job:
    id: str
    spec: JobSpec
    status: JobStatus = JobStatus.PENDING
    current_op: str | None = None
    steps_done: int = 0
    steps_total: int = 0
    indeterminate: bool = False
    error: Msg | None = None
    error_detail: str = ""
    output: Path | None = None
    log: list[str] = field(default_factory=list)
    attempts: int = 1
    created: float = field(default_factory=time.time)
    started: float | None = None
    finished: float | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)

    @property
    def progress(self) -> float | None:
        """0..1 by completed steps, or None when not measurable right now."""
        if self.status is JobStatus.COMPLETED:
            return 1.0
        if self.status in RUNNING_STATUSES:
            if self.indeterminate or self.steps_total <= 0:
                return None
            return self.steps_done / self.steps_total
        if self.steps_total > 0 and self.status in TERMINAL_STATUSES:
            return self.steps_done / self.steps_total
        return 0.0

    @property
    def is_terminal(self) -> bool:
        return self.status in TERMINAL_STATUSES


class _JobReporter:
    def __init__(self, q: "JobQueue", job: Job) -> None:
        self._q, self._job = q, job

    def status(self, status: JobStatus, op: str | None = None) -> None:
        self._q._transition(self._job, status, op=op)

    def progress(self, done: int, total: int, indeterminate: bool) -> None:
        with self._q._lock:
            self._job.steps_done, self._job.steps_total = done, total
            self._job.indeterminate = indeterminate
        self._q._emit("updated", self._job)

    def log(self, line: str) -> None:
        with self._q._lock:
            self._job.log.append(line)
        self._q._emit("updated", self._job)


class JobQueue:
    def __init__(self, run_fn: RunFn, workers: int = 2) -> None:
        self._run_fn = run_fn
        self._workers_n = max(1, int(workers))
        self._lock = threading.RLock()
        self._idle = threading.Condition(self._lock)
        self._jobs: dict[str, Job] = {}
        self._order: list[str] = []
        self._pending: "queue.Queue[str | None]" = queue.Queue()
        self._threads: list[threading.Thread] = []
        self._listeners: list[Listener] = []
        self._ids = itertools.count(1)
        self._closing = False
        self._emitting = 0  # events whose listeners have not finished yet

    # ---------------------------------------------------------------- events
    def add_listener(self, callback: Listener) -> None:
        self._listeners.append(callback)

    def _emit(self, event: str, job: Job, reserved: bool = False) -> None:
        """Notify listeners. ``reserved`` means the caller already counted this
        event (inside the lock that changed the state), so ``wait_idle`` cannot
        return before the listeners saw the final state."""
        if not reserved:
            with self._lock:
                self._emitting += 1
        try:
            for cb in list(self._listeners):
                try:
                    cb(event, job)
                except Exception:  # a broken listener must not kill a worker
                    log.exception("listener_failed")
        finally:
            with self._idle:
                self._emitting -= 1
                self._idle.notify_all()

    # ---------------------------------------------------------------- state
    def _transition_locked(self, job: Job, new: JobStatus, op: str | None = None, **fields) -> None:
        """Apply a status change; caller must hold ``self._lock``."""
        old = job.status
        if new is not old and new not in ALLOWED_TRANSITIONS[old]:
            raise InvalidTransition(f"{old.value} -> {new.value}")
        job.status = new
        job.current_op = op if new in RUNNING_STATUSES else job.current_op
        for key, value in fields.items():
            setattr(job, key, value)
        if new in TERMINAL_STATUSES:
            job.finished = time.time()
            job.indeterminate = False
            self._idle.notify_all()
        log_event(log, 20, "job_status", id=job.id, status=new.value, source=job.spec.source.name)

    def _transition(self, job: Job, new: JobStatus, op: str | None = None, **fields) -> None:
        with self._lock:
            self._transition_locked(job, new, op, **fields)
            self._emitting += 1
        self._emit("updated", job, reserved=True)

    # ------------------------------------------------------------------ API
    def jobs(self) -> list[Job]:
        with self._lock:
            return [self._jobs[i] for i in self._order]

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def add_jobs(self, specs: list[JobSpec]) -> list[Job]:
        added: list[Job] = []
        with self._lock:
            for spec in specs:
                job = Job(id=str(next(self._ids)), spec=spec, steps_total=len(spec.ops))
                self._jobs[job.id] = job
                self._order.append(job.id)
                added.append(job)
        for job in added:
            self._emit("added", job)
            self._pending.put(job.id)
        self._ensure_workers()
        return added

    def add_failed(self, spec: JobSpec, error: Msg, detail: str = "") -> Job:
        """Register a job that already failed before running (e.g. probe error)."""
        with self._lock:
            job = Job(id=str(next(self._ids)), spec=spec, steps_total=len(spec.ops))
            self._jobs[job.id] = job
            self._order.append(job.id)
        self._emit("added", job)
        self._transition(job, S.FAILED, error=error, error_detail=detail)
        return job

    def _ensure_workers(self) -> None:
        with self._lock:
            while len(self._threads) < self._workers_n and not self._closing:
                t = threading.Thread(target=self._worker, name=f"sat-worker-{len(self._threads)}", daemon=True)
                self._threads.append(t)
                t.start()

    def cancel(self, job_id: str) -> None:
        cancelled_now = False
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.is_terminal:
                return
            job.cancel_event.set()
            if job.status is S.PENDING:  # not started: cancel immediately
                self._transition_locked(job, S.CANCELLED)
                self._emitting += 1
                cancelled_now = True
        if cancelled_now:
            self._emit("updated", job, reserved=True)

    def cancel_pending(self) -> int:
        n = 0
        for job in self.jobs():
            if job.status is S.PENDING:
                self.cancel(job.id)
                n += 1
        return n

    def cancel_all(self) -> None:
        for job in self.jobs():
            self.cancel(job.id)

    def retry(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.status not in (S.FAILED, S.CANCELLED):
                return False
            job.cancel_event = threading.Event()
            job.attempts += 1
            job.error, job.error_detail, job.output = None, "", None
            job.log.append(f"--- retry (attempt {job.attempts}) ---")
            job.steps_done, job.steps_total, job.indeterminate = 0, len(job.spec.ops), False
            job.started = job.finished = None
            self._transition_locked(job, S.PENDING)
            self._emitting += 1
        self._emit("updated", job, reserved=True)
        self._pending.put(job_id)
        self._ensure_workers()
        return True

    def retry_failed(self) -> int:
        return sum(1 for j in self.jobs() if j.status is S.FAILED and self.retry(j.id))

    def clear_finished(self) -> int:
        with self._lock:
            gone_ids = [i for i in self._order if self._jobs[i].is_terminal]
            gone = []
            for i in gone_ids:
                gone.append(self._jobs.pop(i))
                self._order.remove(i)
        for job in gone:
            self._emit("removed", job)
        return len(gone)

    def summary(self) -> dict[str, float | int]:
        jobs = self.jobs()
        count = lambda *st: sum(1 for j in jobs if j.status in st)  # noqa: E731
        total = len(jobs)
        finished = sum(1 for j in jobs if j.is_terminal)
        return {
            "total": total,
            "pending": count(S.PENDING),
            "running": sum(1 for j in jobs if j.status in RUNNING_STATUSES),
            "completed": count(S.COMPLETED),
            "failed": count(S.FAILED),
            "cancelled": count(S.CANCELLED),
            "finished": finished,
            "fraction": (finished / total) if total else 0.0,
        }

    def is_busy(self) -> bool:
        return any(not j.is_terminal for j in self.jobs())

    def wait_idle(self, timeout: float | None = None) -> bool:
        end = None if timeout is None else time.monotonic() + timeout
        with self._idle:
            while self.is_busy() or self._emitting > 0:
                remaining = None if end is None else end - time.monotonic()
                if remaining is not None and remaining <= 0:
                    return False
                self._idle.wait(0.1 if remaining is None else min(0.1, remaining))
        return True

    def shutdown(self, timeout: float = 5.0) -> None:
        """Cancel everything and stop the workers (called when the app exits)."""
        with self._lock:
            self._closing = True
        self.cancel_all()
        for _ in self._threads:
            self._pending.put(None)
        for t in self._threads:
            t.join(timeout)

    # -------------------------------------------------------------- workers
    def _worker(self) -> None:
        while True:
            job_id = self._pending.get()
            if job_id is None:
                return
            job = self.get(job_id)
            if job is None:
                continue
            try:
                self._execute(job)
            except Exception:  # never let a worker thread die
                log.exception("worker_error id=%s", job_id)

    def _execute(self, job: Job) -> None:
        with self._lock:
            if job.status is not S.PENDING or job.cancel_event.is_set():
                return
            job.started = time.time()
            self._transition_locked(job, S.ANALYZING)  # claim the job atomically
            self._emitting += 1
        self._emit("updated", job, reserved=True)
        reporter = _JobReporter(self, job)
        try:
            result = self._run_fn(job.spec, reporter, job.cancel_event)
            if result is None or not getattr(result, "output", None):
                raise SatError("err.no_output")
            self._finish(job, S.COMPLETED, output=Path(result.output))
        except CancelledError:
            self._finish(job, S.CANCELLED)
        except SatError as exc:
            log_event(log, 40, "job_failed", id=job.id, error=exc.msg.key, detail=exc.detail[:300])
            self._finish(job, S.FAILED, error=exc.msg, error_detail=exc.detail)
        except Exception:
            log.exception("job_crashed id=%s", job.id)
            self._finish(job, S.FAILED, error=Msg("err.unexpected"), error_detail=traceback.format_exc())

    def _finish(self, job: Job, status: JobStatus, **fields) -> None:
        try:
            self._transition(job, status, **fields)
        except InvalidTransition:  # already terminal: keep the first outcome
            log.exception("late_transition id=%s", job.id)
