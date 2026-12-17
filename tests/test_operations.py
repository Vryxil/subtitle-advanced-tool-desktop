import unittest
from pathlib import Path
import support  # noqa: F401
from subtitle_advanced_tool.core.operations import *  # noqa: F403


class OperationTests(unittest.TestCase):
    def test_validate_rejects_excluded_and_unknown(self):
        for bad in (["s-fix"], ["fix_punctuation"], ["rm -rf /"], [1], "extract", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_ops(bad)
        self.assertEqual(validate_ops(["extract", "purify"]), ["extract", "purify"])

    def test_classify(self):
        self.assertIs(classify_path("a.MKV"), InputKind.MKV)
        for ext in (".srt", ".vtt", ".ssa", ".ass"):
            self.assertIs(classify_path("a" + ext), InputKind.SUBTITLE)
        self.assertIs(classify_path("a.mp4"), InputKind.UNSUPPORTED)

    def test_mkv_needs_extract_first(self):
        self.assertFalse(resolve_ops_for_input(InputKind.MKV, ["purify"]).compatible)
        self.assertFalse(resolve_ops_for_input(InputKind.MKV, ["purify", "extract"]).compatible)
        self.assertTrue(resolve_ops_for_input(InputKind.MKV, ["extract", "purify"]).compatible)

    def test_subtitle_skips_extract_and_convert_for_ass(self):
        r = resolve_ops_for_input(InputKind.SUBTITLE, ["extract", "convert", "sdh"], ".ass")
        self.assertEqual(r.ops, ["sdh"]); self.assertEqual(len(r.notes), 2)
        self.assertFalse(resolve_ops_for_input(InputKind.SUBTITLE, ["extract"], ".srt").compatible)
        self.assertFalse(resolve_ops_for_input(InputKind.SUBTITLE, [], ".srt").compatible)


if __name__ == "__main__":
    unittest.main()
