"""End-to-end with the REAL ffmpeg (a tiny generated MKV with a subtitle stream).

mkvmerge is used for real when installed; otherwise only its ``-J`` listing is
emulated (the track list of the generated file is known). Skipped without ffmpeg.
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path
import support
from subtitle_advanced_tool.core.file_manager import OutputWriter
from subtitle_advanced_tool.core.models import JobSpec
from subtitle_advanced_tool.core.pipeline import PipelineContext, run_pipeline
from subtitle_advanced_tool.core.tools import CommandResult, Toolbox, run_command

FFMPEG = shutil.which("ffmpeg")
REAL_MKVMERGE = shutil.which("mkvmerge")
LISTING = {"tracks": [
    {"id": 0, "type": "video", "codec": "MPEG-4p2", "properties": {"codec_id": "V_MS/VFW/FOURCC"}},
    {"id": 1, "type": "subtitles", "codec": "SubRip/SRT",
     "properties": {"codec_id": "S_TEXT/UTF8", "language": "eng", "track_name": "English"}}]}


def hybrid_runner(args, cancel=None, timeout=None):
    if Path(args[0]).name == "mkvmerge" and not REAL_MKVMERGE:
        return CommandResult(list(args), 0, json.dumps(LISTING), "")
    return run_command(args, cancel, timeout)


@unittest.skipUnless(FFMPEG, "ffmpeg not installed")
class FfmpegIntegration(support.TempDirCase):
    def setUp(self):
        super().setUp()
        srt = self.write("sub.srt", support.SAMPLE_SRT)
        self.mkv = self.tmp / "Show - 04.mkv"
        proc = subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=10:r=5",
                               "-i", str(srt), "-map", "0:v", "-map", "1:s", "-c:v", "mpeg4", "-c:s", "srt", str(self.mkv)],
                              capture_output=True, text=True)
        if proc.returncode != 0 or not self.mkv.exists():
            self.skipTest("this ffmpeg build cannot mux SRT into Matroska: " + proc.stderr[:200])
        self.ctx = PipelineContext(Toolbox(FFMPEG, REAL_MKVMERGE or "/usr/bin/mkvmerge", hybrid_runner),
                                   OutputWriter(), self.tmp / "work")

    def test_extract_copies_real_subtitle_stream(self):
        before = self.mkv.read_bytes()
        res = run_pipeline(JobSpec(self.mkv, ["extract"], self.tmp / "out", track_id=1, track_codec="S_TEXT/UTF8"), self.ctx)
        self.assertEqual(res.output.name, "04.srt")
        text = res.output.read_text(encoding="utf-8")
        self.assertIn("Hello there", text)
        self.assertEqual(self.mkv.read_bytes(), before)  # MKV untouched

    def test_extract_then_convert_and_clean_with_real_ffmpeg(self):
        spec = JobSpec(self.mkv, ["extract", "convert", "sdh", "purify"], self.tmp / "out", track_id=1, track_codec="S_TEXT/UTF8")
        res = run_pipeline(spec, self.ctx)
        self.assertEqual(res.output.suffix, ".ass")
        out = res.output.read_text(encoding="utf-8")
        self.assertIn("Hello there", out)
        self.assertNotIn("door slams", out)
        self.assertNotIn("JOHN:", out)

    def test_srt_conversion_keeps_source(self):
        srt = self.write("keep.srt", support.SAMPLE_SRT)
        res = run_pipeline(JobSpec(srt, ["convert"], self.tmp / "out"), self.ctx)
        self.assertTrue(srt.exists())
        self.assertIn("[Events]", res.output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
