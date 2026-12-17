"""Finished-job history for the dashboard (JSON, capped, thread-safe)."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from pathlib import Path

from ..utils.logging import get_logger
from ..utils.paths import state_dir
from .job_queue import Job
from .models import JobStatus

log = get_logger("history")
MAX_RECORDS = 500


class HistoryStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (state_dir() / "history.json")
        self._lock = threading.Lock()
        self._records: list[dict] = []
        self._seen: set[tuple[str, int]] = set()
        self._load()

    def _load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                self._records = [r for r in data if isinstance(r, dict)][-MAX_RECORDS:]
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            log.warning("history_unreadable error=%s", exc)

    def record(self, job: Job) -> bool:
        """Store a finished job once per attempt; returns True if added."""
        if not job.is_terminal:
            return False
        key = (job.id, job.attempts)
        with self._lock:
            if key in self._seen:
                return False
            self._seen.add(key)
            self._records.append(
                {
                    "time": job.finished or time.time(),
                    "source": str(job.spec.source),
                    "name": job.spec.display_name,
                    "ops": list(job.spec.ops),
                    "status": job.status.value,
                    "output": str(job.output) if job.output else "",
                    "error": job.error.key if job.error else "",
                }
            )
            self._records = self._records[-MAX_RECORDS:]
            self._save_locked()
        return True

    def _save_locked(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".history-", suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self._records, fh, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError as exc:
            log.warning("history_save_failed error=%s", exc)

    def recent(self, n: int = 10) -> list[dict]:
        with self._lock:
            return list(reversed(self._records[-n:]))

    def counts(self) -> dict[str, int]:
        with self._lock:
            out = {s.value: 0 for s in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED)}
            for r in self._records:
                if r.get("status") in out:
                    out[r["status"]] += 1
            out["total"] = len(self._records)
            return out

    def clear(self) -> None:
        with self._lock:
            self._records = []
            self._save_locked()
