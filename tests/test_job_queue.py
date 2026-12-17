import threading
import time
import unittest
from pathlib import Path
import support
from subtitle_advanced_tool.core.errors import CancelledError, SatError
from subtitle_advanced_tool.core.job_queue import JobQueue
from subtitle_advanced_tool.core.models import JobSpec, JobStatus, PipelineResult


def spec(name="a.ass"):
    return JobSpec(Path(name), ["purify"], Path("/tmp/out"))


class JobQueueTests(unittest.TestCase):
    def make(self, fn, workers=2):
        q = JobQueue(fn, workers)
        self.addCleanup(q.shutdown)
        return q

    def test_success_and_failure_do_not_stop_batch(self):
        def run(s, rep, cancel):
            if "bad" in s.source.name:
                raise SatError("err.load_failed", "boom")
            return PipelineResult(Path("/o/" + s.source.name))
        q = self.make(run)
        jobs = q.add_jobs([spec("a.ass"), spec("bad.ass"), spec("c.ass")])
        self.assertTrue(q.wait_idle(5))
        self.assertEqual([j.status for j in jobs], [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.COMPLETED])
        self.assertEqual(jobs[1].error.key, "err.load_failed")
        s = q.summary()
        self.assertEqual((s["completed"], s["failed"], s["finished"], s["fraction"]), (2, 1, 3, 1.0))

    def test_unexpected_exception_is_failed_not_fatal(self):
        q = self.make(lambda s, r, c: 1 / 0, workers=1)
        j = q.add_jobs([spec(), spec("b.ass")])
        self.assertTrue(q.wait_idle(5))
        self.assertTrue(all(x.status is JobStatus.FAILED and x.error.key == "err.unexpected" for x in j))

    def test_no_output_is_failure(self):
        q = self.make(lambda s, r, c: None)
        (j,) = q.add_jobs([spec()]); q.wait_idle(5)
        self.assertIs(j.status, JobStatus.FAILED)

    def test_cancel_pending_and_running(self):
        gate = threading.Event()
        def run(s, rep, cancel):
            rep.status(JobStatus.PROCESSING, "purify")
            while not gate.is_set():
                if cancel.is_set():
                    raise CancelledError()
                time.sleep(0.01)
            return PipelineResult(Path("/o/x"))
        q = self.make(run, workers=1)
        a, b, c = q.add_jobs([spec("a.ass"), spec("b.ass"), spec("c.ass")])
        deadline = time.time() + 5
        while a.status is not JobStatus.PROCESSING and time.time() < deadline:
            time.sleep(0.01)
        self.assertEqual(q.cancel_pending(), 2)
        self.assertIs(b.status, JobStatus.CANCELLED)
        q.cancel(a.id)
        self.assertTrue(q.wait_idle(5))
        self.assertIs(a.status, JobStatus.CANCELLED)
        self.assertIs(c.status, JobStatus.CANCELLED)

    def test_retry_failed(self):
        state = {"fail": True}
        def run(s, rep, cancel):
            if state["fail"]:
                raise SatError("err.load_failed")
            return PipelineResult(Path("/o/ok.ass"))
        q = self.make(run)
        (j,) = q.add_jobs([spec()]); q.wait_idle(5)
        self.assertIs(j.status, JobStatus.FAILED)
        state["fail"] = False
        self.assertEqual(q.retry_failed(), 1)
        q.wait_idle(5)
        self.assertIs(j.status, JobStatus.COMPLETED)
        self.assertEqual((j.attempts, j.error), (2, None))
        self.assertFalse(q.retry(j.id))  # completed jobs cannot be retried

    def test_add_failed_registers_planning_failure(self):
        q = self.make(lambda s, r, c: PipelineResult(Path("/o")))
        from subtitle_advanced_tool.localization.translations import Msg
        j = q.add_failed(spec(), Msg("err.no_subtitles", {"file": "a.mkv"}))
        self.assertIs(j.status, JobStatus.FAILED)
        self.assertEqual(q.summary()["failed"], 1)

    def test_progress_is_none_when_indeterminate(self):
        seen = []
        def run(s, rep, cancel):
            rep.status(JobStatus.EXTRACTING, "extract")
            rep.progress(0, 2, True)
            seen.append(q.jobs()[0].progress)
            rep.progress(1, 2, False)
            seen.append(q.jobs()[0].progress)
            return PipelineResult(Path("/o/x"))
        q = self.make(run, 1)
        q.add_jobs([spec()]); q.wait_idle(5)
        self.assertEqual(seen, [None, 0.5])

    def test_listener_errors_are_isolated_and_clear_finished(self):
        events = []
        q = self.make(lambda s, r, c: PipelineResult(Path("/o/x")), 1)
        q.add_listener(lambda e, j: 1 / 0)
        q.add_listener(lambda e, j: events.append(e))
        q.add_jobs([spec()]); q.wait_idle(5)
        self.assertIn("added", events)
        self.assertEqual(q.clear_finished(), 1)
        self.assertIn("removed", events)
        self.assertEqual(q.jobs(), [])


if __name__ == "__main__":
    unittest.main()
