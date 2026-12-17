import re
import unittest
from pathlib import Path
import support
import pysubs2
from subtitle_advanced_tool.core import ass_engine
from subtitle_advanced_tool.core.ass_engine import process_ass_file


class AssEngineTests(support.TempDirCase):
    def setUp(self):
        super().setUp()
        self.src = self.write("in.ass", support.SAMPLE_ASS)

    def run_engine(self, **flags):
        out = self.tmp / "out.ass"
        res = process_ass_file(self.src, out, **flags)
        return res, (out.read_text() if out.exists() else "")

    def texts(self, content):
        return [l.split(",", 9)[9] for l in content.splitlines() if l.startswith("Dialogue:")]

    def test_purify_removes_comments_signs_karaoke_dupes(self):
        res, out = self.run_engine(do_purify=True)
        self.assertTrue(res.ok)
        t = self.texts(out)
        self.assertEqual(t.count("{\\b1}Hello there{\\b0}"), 1)
        self.assertFalse(any("SIGN" in x or "\\k10" in x for x in t))
        self.assertNotIn("a comment", out)

    def test_sdh_cleanup(self):
        res, out = self.run_engine(do_sdh=True)
        t = " ".join(self.texts(out))
        self.assertNotIn("[door slams]", t)
        self.assertNotIn("JOHN:", t)
        self.assertNotIn("(laughs)", t)
        self.assertNotIn("♪", t)

    def test_styles(self):
        res, out = self.run_engine(do_styles=True)
        self.assertRegex(out, r"Style: Default,Arial,34(\.0)?,")  # 720 * 0.048
        self.assertNotIn("Original Script", out)
        self.assertIn("ScaledBorderAndShadow: yes", out)
        self.assertNotIn("{\\b1}", out)

    def test_empty_result_saves_nothing(self):
        only = self.write("only.ass", support.SAMPLE_ASS.split("[Events]")[0] +
                          "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                          "Dialogue: 0,0:00:01.00,0:00:02.00,Default,,0,0,0,,[noise]\n")
        out = self.tmp / "o.ass"
        res = process_ass_file(only, out, do_sdh=True)
        self.assertFalse(res.ok); self.assertEqual(res.code, "empty")
        self.assertFalse(out.exists())

    def test_load_error(self):
        bad = self.write("bad.ass", "not a subtitle")
        res = process_ass_file(bad, self.tmp / "o.ass", do_purify=True)
        self.assertEqual(res.code, "load_error")

    def test_input_never_modified(self):
        before = self.src.read_bytes()
        self.run_engine(do_purify=True, do_styles=True, do_sdh=True)
        self.assertEqual(self.src.read_bytes(), before)

    def test_fix_punctuation_is_not_present(self):
        code = Path(ass_engine.__file__).read_text(encoding="utf-8")
        code = re.sub(r'^"""[\s\S]*?"""', "", code, count=1)
        self.assertNotIn("prev_line", code)
        self.assertNotIn("punct", code.lower())


if __name__ == "__main__":
    unittest.main()
