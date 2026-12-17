"""Qt-free logic behind the redesigned UI: drop routing, quick actions, activity state, theme tokens."""
import re
import unittest
from types import SimpleNamespace

import support
from subtitle_advanced_tool.core.models import JobStatus
from subtitle_advanced_tool.ui.activity import build_activity_state
from subtitle_advanced_tool.ui.intents import QUICK_ACTIONS, route_paths
from subtitle_advanced_tool.ui.styles.tokens import DARK, LIGHT


class RouteTests(support.TempDirCase):
    def test_only_mkv_goes_to_extract(self):
        d = route_paths([self.write("a - 01.mkv"), self.write("a - 02.mkv")])
        self.assertEqual((d.target, len(d.paths)), ("extract", 2))

    def test_only_subtitles_go_to_process(self):
        d = route_paths([self.write("a.srt"), self.write("b.ass")])
        self.assertEqual(d.target, "process")

    def test_mixed_goes_to_batch(self):
        d = route_paths([self.write("a.srt"), self.write("b.mkv")])
        self.assertEqual(d.target, "batch")
        self.assertEqual(d.counts, {"mkv": 1, "subtitle": 1})

    def test_unsupported_is_counted_and_nothing_to_do_gives_none(self):
        d = route_paths([self.write("notes.txt"), self.write("pic.png")])
        self.assertIsNone(d.target)
        self.assertEqual(d.unsupported, 2)

    def test_folders_are_scanned_and_naturally_sorted(self):
        self.write("dir/Show - 10.mkv"); self.write("dir/Show - 2.mkv"); self.write("dir/.hidden.mkv")
        d = route_paths([self.tmp / "dir"])
        self.assertEqual([p.name for p in d.paths], ["Show - 2.mkv", "Show - 10.mkv"])
        self.assertEqual(d.target, "extract")

    def test_nested_only_with_recursive(self):
        self.write("dir/sub/x.srt")
        self.assertIsNone(route_paths([self.tmp / "dir"], recursive=False).target)
        self.assertEqual(route_paths([self.tmp / "dir"], recursive=True).target, "process")


class QuickActionTests(unittest.TestCase):
    def test_actions_only_use_existing_operations(self):
        from subtitle_advanced_tool.core.operations import ALL_OPS
        for a in QUICK_ACTIONS:
            self.assertTrue(set(a.ops) <= set(ALL_OPS), a)
            self.assertIn(a.target, ("extract", "process", "batch"))

    def test_anime_matches_the_full_processing_profile_order(self):
        anime = next(a for a in QUICK_ACTIONS if a.key == "anime")
        self.assertEqual(list(anime.ops), ["purify", "styles", "sdh"])


def _job(status, progress=None, log=(), op=None):
    return SimpleNamespace(status=status, progress=progress, log=list(log), error=None, current_op=op,
                           spec=SimpleNamespace(display_name="a.mkv"))


def _summary(**kw):
    base = dict(total=0, finished=0, failed=0, cancelled=0, running=0, pending=0, fraction=0.0)
    base.update(kw)
    return base


class ActivityStateTests(unittest.TestCase):
    def test_idle(self):
        self.assertEqual(build_activity_state(_summary(), []).tone, "idle")

    def test_busy_unmeasurable_is_indeterminate_not_fabricated(self):
        st = build_activity_state(_summary(total=1, running=1), [_job(JobStatus.EXTRACTING, None, ["x"], "extract")])
        self.assertEqual((st.tone, st.indeterminate, st.current_op), ("busy", True, "extract"))
        self.assertEqual(st.log_tail, ["x"])

    def test_measured_progress_is_not_indeterminate(self):
        st = build_activity_state(_summary(total=1, running=1, fraction=0.5), [_job(JobStatus.PROCESSING, 0.5)])
        self.assertFalse(st.indeterminate)
        self.assertEqual(st.fraction, 0.5)

    def test_finished_tones(self):
        done = build_activity_state(_summary(total=1, finished=1), [_job(JobStatus.COMPLETED, 1.0, ["ok"])])
        bad = build_activity_state(_summary(total=2, finished=2, failed=1), [_job(JobStatus.FAILED, None, ["boom"])])
        self.assertEqual((done.tone, bad.tone), ("ok", "error"))

    def test_log_is_trimmed(self):
        st = build_activity_state(_summary(total=1, running=1), [_job(JobStatus.PROCESSING, 0.1, [str(i) for i in range(500)])], tail=10)
        self.assertEqual(len(st.log_tail), 10)
        self.assertEqual(st.log_tail[-1], "499")


class ThemeTests(unittest.TestCase):
    def test_both_themes_define_the_same_tokens(self):
        self.assertEqual(set(DARK), set(LIGHT))

    def test_stylesheet_has_no_unresolved_tokens_and_no_unsupported_qss(self):
        from subtitle_advanced_tool.ui.theme import stylesheet
        for theme in ("dark", "light"):
            css = stylesheet(theme, "Inter")
            self.assertIsNone(re.search(r"@[a-z_0-9]+", css), theme)
            self.assertNotIn("letter-spacing", css)  # not supported by Qt style sheets
            self.assertNotRegex(css, r"\d\.\d+px")  # fractional borders are ignored by Qt

    def test_styles_are_packaged(self):
        text = (support.ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("resources/styles/*.qss", text)
        self.assertIn("resources/styles *.qss", (support.ROOT / "MANIFEST.in").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
