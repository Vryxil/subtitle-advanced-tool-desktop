"""Re-emits queue events (worker threads) as Qt signals (GUI thread)."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from ..core.job_queue import Job, JobQueue


class QueueBridge(QObject):
    job_event = Signal(str, str)  # event ("added" | "updated" | "removed"), job id

    def __init__(self, queue: JobQueue) -> None:
        super().__init__()
        queue.add_listener(self._on_event)

    def _on_event(self, event: str, job: Job) -> None:  # called from worker threads
        self.job_event.emit(event, job.id)
