import threading
import unittest
from pathlib import Path
import support
from subtitle_advanced_tool.core.errors import CancelledError, DependencyMissingError, SatError
from subtitle_advanced_tool.core.extraction import parse_mkvmerge_json, probe_tracks
from subtitle_advanced_tool.core.file_manager import OutputWriter
from subtitle_advanced_tool.core.models import JobSpec, JobStatus
from subtitle_advanced_tool.core.pipeline import PipelineContext, default_output_name, expected_extension, run_pipeline
from subtitle_advanced_tool.core.tools import Toolbox


class Rec:
    def __init__(self): self.events = []
    def status(self, s, op=None): self.events.append(("status", s, op))
    def progress(self, d, t, i): self.events.append(("progress", d, t, i))
    def log(self, l): self.events.append(("log", l))


class PipelineTests(support.TempDirCase):
    def ctx(self, **kw):
        return PipelineContext(support.fake_toolbox(**kw), OutputWriter(), self.tmp / "work")

    def test_probe_parsing_defaults(self):
        tracks = parse_mkvmerge_json('{"tracks":[{"id":3,"type":"subtitles","properties":{}}]}')
        self.assertEqual((tracks[0].codec_id, tracks[0].language, tracks[0].name), ("N/A", "und", "-"))

    def test_probe_accepts_exit_code_1_rejects_2(self):
        tb = support.fake_toolbox()
        self.assertEqual(len(probe_tracks(tb, Path("x.mkv"))), 3)
        tb2 = support.fake_toolbox(fail_on="mkvmerge")
        with self.assertRaises(SatError) as c:
            probe_tracks(tb2, Path("x.mkv"))
        self.assertEqual(c.exception.msg.key, "err.probe_failed")

    def test_mkv_extract_only(self):
        mkv = self.write("Show - 05.mkv", "video")
        spec = JobSpec(mkv, ["extract"], self.tmp / "out", track_id=2, track_codec="S_TEXT/ASS")
        res = run_pipeline(spec, self.ctx())
        self.assertEqual(res.output.name, "05.ass")
        self.assertEqual(mkv.read_text(), "video")
        cmd = next(c for c in self.ctx().toolbox.runner.calls) if False else None  # noqa: F841

    def test_extract_command_is_legacy_command(self):
        mkv = self.write("a.mkv")
        c = self.ctx()
        run_pipeline(JobSpec(mkv, ["extract"], self.tmp / "o", track_id=3, track_codec="S_TEXT/UTF8"), c)
        ff = [a for a in c.toolbox.runner.calls if a[0].endswith("ffmpeg")][0]
        self.assertEqual(ff[1:6], ["-y", "-i", str(mkv), "-map", "0:3"])
        self.assertEqual(ff[6:8], ["-c", "copy"]); self.assertEqual(ff[-2:], ["-loglevel", "error"])

    def test_chained_pipeline_srt(self):
        srt = self.write("ep.srt", support.SAMPLE_SRT)
        before = srt.read_bytes()
        spec = JobSpec(srt, ["convert", "sdh", "purify", "styles"], self.tmp / "out")
        rec = Rec()
        res = run_pipeline(spec, self.ctx(), rec)
        self.assertEqual(res.output.suffix, ".ass")
        self.assertEqual(srt.read_bytes(), before)  # original untouched and not deleted
        self.assertNotIn("door slams", res.output.read_text())
        self.assertIn(JobStatus.PROCESSING, [e[1] for e in rec.events if e[0] == "status"])
        done = [e for e in rec.events if e[0] == "progress"][-1]
        self.assertEqual(done[1], done[2])

    def test_auto_convert_before_cleaning(self):
        srt = self.write("ep.srt", support.SAMPLE_SRT)
        c = self.ctx()
        res = run_pipeline(JobSpec(srt, ["sdh"], self.tmp / "o"), c)
        self.assertEqual(res.output.suffix, ".ass")
        self.assertEqual(len(c.toolbox.runner.calls), 1)

    def test_conversion_never_deletes_source(self):
        srt = self.write("ep.srt", support.SAMPLE_SRT)
        run_pipeline(JobSpec(srt, ["convert"], self.tmp / "o"), self.ctx())
        self.assertTrue(srt.exists())

    def test_output_never_overwritten(self):
        ass = self.write("ep.ass", support.SAMPLE_ASS)
        out = self.write("o/ep.ass", "KEEP ME")
        res = run_pipeline(JobSpec(ass, ["purify"], self.tmp / "o"), self.ctx())
        self.assertEqual(out.read_text(), "KEEP ME")
        self.assertEqual(res.output.name, "ep (2).ass")

    def test_image_track_extract_ok_but_not_processable(self):
        mkv = self.write("a.mkv")
        with self.assertRaises(SatError) as c:
            run_pipeline(JobSpec(mkv, ["extract", "purify"], self.tmp / "o", track_id=4, track_codec="S_HDMV/PGS"), self.ctx())
        self.assertEqual(c.exception.msg.key, "err.image_subtitle")

    def test_errors(self):
        ass = self.write("ep.ass", support.SAMPLE_ASS)
        with self.assertRaises(SatError) as c:
            run_pipeline(JobSpec(self.tmp / "gone.ass", ["purify"], self.tmp), self.ctx())
        self.assertEqual(c.exception.msg.key, "err.source_missing")
        with self.assertRaises(SatError) as c:
            run_pipeline(JobSpec(ass, ["purify"], self.tmp / "o", output_name="../evil"), self.ctx())
        self.assertEqual(c.exception.msg.key, "err.bad_filename")
        with self.assertRaises(DependencyMissingError):
            run_pipeline(JobSpec(self.write("e.srt", support.SAMPLE_SRT), ["convert"], self.tmp / "o"),
                         PipelineContext(Toolbox(None, None), OutputWriter(), self.tmp / "w"))

    def test_cancel_leaves_no_output_and_cleans_temp(self):
        ev = threading.Event(); ev.set()
        ass = self.write("ep.ass", support.SAMPLE_ASS)
        with self.assertRaises(CancelledError):
            run_pipeline(JobSpec(ass, ["purify"], self.tmp / "o"), self.ctx(), cancel=ev)
        self.assertFalse((self.tmp / "o").exists() and any((self.tmp / "o").iterdir()))
        self.assertEqual(list((self.tmp / "work").glob("sat-*")) if (self.tmp / "work").exists() else [], [])

    def test_expected_extension_and_default_name(self):
        s = JobSpec(Path("Show - 07.mkv"), ["extract", "sdh"], Path("."), track_codec="S_TEXT/UTF8")
        self.assertEqual(expected_extension(s), ".ass")
        self.assertEqual(default_output_name(s), "07.ass")


if __name__ == "__main__":
    unittest.main()
