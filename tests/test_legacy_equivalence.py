"""Run the ORIGINAL embedded Python of the bash script and the new engine on the
same input and compare the files they write."""
import itertools
import re
import subprocess
import sys
import unittest
from pathlib import Path
import support
import pysubs2
from subtitle_advanced_tool.core.ass_engine import process_ass_file

LEGACY = support.ROOT / "legacy" / "subtitle-advanced-tool.sh"


def legacy_python() -> str:
    text = LEGACY.read_text(encoding="utf-8")
    m = re.search(r"python3 - [^\n]*<< 'EOF'\n(.*?)\nEOF\n", text, re.S)
    assert m, "embedded python not found"
    return m.group(1)


@unittest.skipUnless(LEGACY.exists(), "legacy script missing")
class LegacyEquivalence(support.TempDirCase):
    def run_legacy(self, path: Path, out_dir: Path, purify, styles, sdh):
        flag = lambda v: "s" if v else "n"  # noqa: E731
        argv = [str(path), str(out_dir), flag(purify), flag(styles), flag(sdh), "n"]  # fix-punct always off
        env = {"PATH": "/usr/bin:/bin"}
        if getattr(pysubs2, "IS_FAKE", False):
            env["PYTHONPATH"] = str(support.FAKES)
        return subprocess.run([sys.executable, "-c", legacy_python().replace("if __name__", "if __name__", 1), *argv],
                              capture_output=True, text=True, env=env)

    def test_all_flag_combinations_match(self):
        src_text = support.SAMPLE_ASS
        for flags in itertools.product([False, True], repeat=3):
            if not any(flags):
                continue
            with self.subTest(flags=flags):
                tag = "".join("sn"[not f] for f in flags)
                src = self.write(f"in-{tag}/input.ass", src_text)
                legacy_dir = self.tmp / f"legacy-{tag}"
                new_out = self.tmp / f"new-{tag}.ass"
                proc = self.run_legacy(src, legacy_dir, *flags)
                res = process_ass_file(src, new_out, *flags)
                self.assertTrue(res.ok)
                self.assertEqual((legacy_dir / "input.ass").read_bytes(), new_out.read_bytes(),
                                 proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
