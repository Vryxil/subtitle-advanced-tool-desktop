"""Composition root: wires settings, profiles, queue, history and tools together."""

from __future__ import annotations

from pathlib import Path

from ..localization.translations import resolve_language, translator
from ..profiles.profile_manager import ProfileManager
from ..utils.dependencies import check_dependencies
from ..utils.logging import get_logger, log_event, setup_logging
from .batch_manager import BatchPlan, BuildResult, build_jobs
from .extraction import SubtitleTrack, probe_tracks
from .file_manager import OutputWriter, cleanup_stale_workdirs
from .history import HistoryStore
from .job_queue import Job, JobQueue
from .models import JobSpec, PipelineResult, Reporter
from .pipeline import PipelineContext, run_pipeline
from .settings import SettingsStore
from .tools import Toolbox

log = get_logger("app")


class AppContext:
    def __init__(
        self,
        settings: SettingsStore | None = None,
        profiles: ProfileManager | None = None,
        history: HistoryStore | None = None,
        toolbox: Toolbox | None = None,
    ) -> None:
        self.settings_store = settings or SettingsStore()
        self.settings = self.settings_store.load()
        setup_logging(self.settings.log_level)
        translator.set_language(resolve_language(self.settings.language))
        self.profiles = profiles or ProfileManager(seed_language=translator.language)
        self.history = history or HistoryStore()
        self.toolbox = toolbox or Toolbox.discover()
        self.writer = OutputWriter()
        removed = cleanup_stale_workdirs(self.settings.effective_temp_dir())
        log_event(log, 20, "startup", language=translator.language, stale_workdirs_removed=len(removed))
        for dep in check_dependencies(with_versions=False, toolbox=self.toolbox):
            log_event(log, 20 if dep.ok else 40, "dependency", name=dep.name, ok=dep.ok, path=dep.path)
        self.queue = JobQueue(self._run_job, workers=self.settings.parallel_jobs)
        self.queue.add_listener(self._record_history)

    # ---- pipeline glue -------------------------------------------------------
    def _run_job(self, spec: JobSpec, reporter: Reporter, cancel) -> PipelineResult:
        ctx = PipelineContext(
            self.toolbox,
            self.writer,
            self.settings.effective_temp_dir(),
            self.settings.keep_temp_on_failure,
        )
        return run_pipeline(spec, ctx, reporter, cancel)

    def _record_history(self, event: str, job: Job) -> None:
        if event == "updated" and job.is_terminal:
            self.history.record(job)

    # ---- helpers for the GUI -------------------------------------------------
    def probe(self, path: Path) -> list[SubtitleTrack]:
        return probe_tracks(self.toolbox, path)

    def build(self, plan: BatchPlan) -> BuildResult:
        return build_jobs(plan, self.probe, self.settings.effective_output_dir())

    def submit(self, built: BuildResult) -> list[Job]:
        """Queue the runnable jobs and register planning failures as FAILED jobs."""
        for f in built.failed:
            self.queue.add_failed(f.spec, f.error, f.detail)
        return self.queue.add_jobs(built.specs)

    def shutdown(self) -> None:
        self.queue.shutdown()
