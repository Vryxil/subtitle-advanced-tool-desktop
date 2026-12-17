import unittest
from pathlib import Path
import support
from subtitle_advanced_tool.core.models import JobSpec
from subtitle_advanced_tool.core.subtitle_processing import preview_pipeline
from subtitle_advanced_tool.core.tools import Toolbox
from subtitle_advanced_tool.utils.dependencies import check_dependencies, missing_dependencies, required_for_specs


class DepTests(support.TempDirCase):
    def test_toolbox_paths_are_what_is_reported(self):
        deps = {d.name: d for d in check_dependencies(False, Toolbox(None, "/usr/bin/mkvmerge"))}
        self.assertFalse(deps["ffmpeg"].ok); self.assertTrue(deps["mkvmerge"].ok)
        self.assertEqual(deps["ffmpeg"].arch_package, "ffmpeg")
        self.assertEqual(deps["mkvmerge"].arch_package, "mkvtoolnix-cli")
        self.assertIn("ffmpeg", [d.name for d in missing_dependencies(Toolbox(None, None))])

    def test_required_for_specs(self):
        mkv = JobSpec(Path("a.mkv"), ["extract"], Path("."))
        self.assertEqual(required_for_specs([mkv]), {"mkvmerge", "ffmpeg"})
        ass = JobSpec(Path("a.ass"), ["sdh"], Path("."))
        self.assertEqual(required_for_specs([ass]), {"pysubs2"})
        srt = JobSpec(Path("a.srt"), ["convert"], Path("."))
        self.assertEqual(required_for_specs([srt]), {"ffmpeg"})

    def test_preview_changes_nothing(self):
        src = self.write("a.ass", support.SAMPLE_ASS)
        before = src.read_bytes()
        rows = preview_pipeline(support.fake_toolbox(), src, ["purify", "sdh"], self.tmp / "w")
        self.assertEqual([r.op for r in rows], ["purify", "sdh"])
        self.assertTrue(rows[0].after < rows[0].before)
        self.assertEqual(src.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir() if p.name != "w"), ["a.ass"])


if __name__ == "__main__":
    unittest.main()
