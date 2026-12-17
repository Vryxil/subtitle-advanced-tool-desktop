"""Redesigned shell (sidebar, home, activity bar, toasts, advanced options) against the Qt double."""
import threading
import unittest

import support
from PySide6.QtWidgets import QApplication, QMessageBox

from subtitle_advanced_tool.core.models import JobStatus
from subtitle_advanced_tool.localization.translations import tr
from subtitle_advanced_tool.ui.intents import QUICK_ACTIONS
from subtitle_advanced_tool.ui.main_window import NARROW_WIDTH, PAGE_ORDER

from test_gui_flows import GuiCase  # noqa: F401  (also skips this module with real PySide6)


class HomeRoutingTests(GuiCase):
    def test_dropping_mkv_opens_extraction_with_the_files(self):
        self.pages["dashboard"].files_dropped.emit([self.write("Show - 01.mkv")])
        self.assertEqual(self.win.sidebar.current(), "extract")
        self.assertEqual(self.pages["extract"].table.rowCount(), 3)
        self.assertEqual(self.win.toasts.history[-1][0], "info")

    def test_dropping_subtitles_opens_processing(self):
        self.win.handle_drop([self.write("a.srt", support.SAMPLE_SRT)])
        self.assertEqual(self.win.sidebar.current(), "process")
        self.assertEqual(self.pages["process"].files.count(), 1)

    def test_mixed_drop_opens_batch(self):
        self.win.handle_drop([self.write("a.srt", support.SAMPLE_SRT), self.write("b.mkv")])
        self.assertEqual(self.win.sidebar.current(), "batch")
        self.assertEqual(self.pages["batch"].table.rowCount(), 2)

    def test_unsupported_drop_stays_home_and_warns(self):
        self.win.handle_drop([self.write("notes.txt")])
        self.assertEqual(self.win.sidebar.current(), "dashboard")
        self.assertEqual(self.win.toasts.history[-1][0], "warning")

    def test_dropping_never_modifies_or_starts_anything(self):
        mkv = self.write("Show - 01.mkv", "video")
        self.win.handle_drop([mkv])
        self.assertEqual(self.jobs(), [])
        self.assertEqual(mkv.read_text(), "video")

    def test_quick_actions_preload_the_pipeline(self):
        for qa in QUICK_ACTIONS:
            self.pages["dashboard"].quick_action.emit(qa.key)
            self.assertEqual(self.win.sidebar.current(), qa.target)
            if qa.ops:
                self.assertEqual(self.pages[qa.target].ops.ops(), list(qa.ops))

    def test_quick_action_cards_are_translated(self):
        self.ctx.settings_store.update(language="es")
        card = self.pages["dashboard"].quick_cards["sdh"]
        self.assertEqual(card.title_label.text(), tr("quick.sdh"))
        self.assertNotEqual(card.title_label.text(), "Clean SDH")


class ShellTests(GuiCase):
    def test_every_page_is_reachable_and_marked_active(self):
        for i, key in enumerate(PAGE_ORDER):
            self.win.go(key)
            self.assertEqual(self.win.stack.currentIndex(), i)
            self.assertEqual(self.win.sidebar.current(), key)

    def test_sidebar_collapses_on_narrow_windows_unless_user_chose(self):
        self.win.resize(NARROW_WIDTH - 100, 700); self.win.on_resized()
        self.assertTrue(self.win.sidebar.is_collapsed())
        self.win.resize(NARROW_WIDTH + 300, 700); self.win.on_resized()
        self.assertFalse(self.win.sidebar.is_collapsed())
        self.win.sidebar.set_collapsed(True, user=True)
        self.win.resize(NARROW_WIDTH + 400, 700); self.win.on_resized()
        self.assertTrue(self.win.sidebar.is_collapsed())  # the user's choice wins

    def test_queue_badge_counts_pending_and_running(self):
        gate = threading.Event(); self.ctx.toolbox.runner.delay_event = gate
        self.addCleanup(gate.set)
        page = self.pages["batch"]
        page.add_paths([self.write(f"S - 0{i}.mkv") for i in range(1, 4)]); page.ops.set_ops(["extract"])
        page.start.click()
        self.assertEqual(self.win.sidebar.entries["queue"].badge.text(), "3")
        gate.set(); self.wait()
        self.assertEqual(self.win.sidebar.entries["queue"].badge.text(), "0")

    def test_activity_bar_follows_the_queue_and_never_invents_progress(self):
        gate = threading.Event(); self.ctx.toolbox.runner.delay_event = gate
        self.addCleanup(gate.set)
        self.assertEqual(self.win.activity.state.tone, "idle")
        page = self.pages["extract"]; page.add_paths([self.write("a.mkv")]); page.start.click()
        import time
        for _ in range(200):
            if self.win.activity.state.indeterminate:
                break
            time.sleep(0.01)
        self.assertEqual(self.win.activity.state.tone, "busy")
        self.assertEqual((self.win.activity.progress.minimum(), self.win.activity.progress.maximum()), (0, 0))
        gate.set(); self.wait()
        self.assertEqual(self.win.activity.state.tone, "ok")
        self.assertEqual(self.win.activity.dot.property("state"), "ok")

    def test_failed_batch_shows_error_toast_that_does_not_auto_dismiss(self):
        self.ctx.toolbox.runner.fail_on = "-map"
        page = self.pages["batch"]; page.add_paths([self.write("Show - 03.mkv")]); page.ops.set_ops(["extract"])
        page.start.click(); self.wait()
        kind, title, _text = self.win.toasts.history[-1]
        self.assertEqual((kind, title), ("error", tr("toast.batch_failed")))
        self.assertTrue(self.win.activity.log_panel.isVisible())
        from PySide6.QtCore import QTimer
        QTimer.flush()
        self.assertTrue(any(t.kind == "error" for t in self.win.toasts.toasts))

    def test_toast_limit_and_dismiss(self):
        for i in range(8):
            self.win.toasts.show("info", f"t{i}")
        self.assertLessEqual(len(self.win.toasts.toasts), 4)
        self.win.toasts.dismiss(self.win.toasts.toasts[0])
        self.assertLessEqual(len(self.win.toasts.toasts), 4)


class AdvancedOptionsTests(GuiCase):
    def test_secondary_options_start_collapsed_and_expand(self):
        for page in (self.pages["process"].g_out, self.pages["extract"].g_opts, self.pages["batch"].g_adv):
            self.assertFalse(page.is_expanded())
            page.set_expanded(True)
            self.assertTrue(page.is_expanded())

    def test_collapsed_options_still_apply(self):
        # output chosen inside the collapsed section must still be honoured
        page = self.pages["process"]
        page.add_paths([self.write("a.ass", support.SAMPLE_ASS)])
        page.output.kind.setCurrentIndex(page.output.kind.findData("source"))
        page.ops.set_ops(["purify"])
        page.start.click(); self.wait()
        self.assertEqual(self.jobs()[0].output.parent, self.tmp)
        self.assertIn("Output", page.g_out.summary.text())


class PipelineEditorTests(GuiCase):
    def test_add_remove_and_reorder(self):
        ed = self.pages["batch"].ops
        ed.set_ops([]); self.assertEqual(ed.ops(), [])
        ed.add_op("purify"); ed.add_op("sdh"); ed.add_op("styles")
        self.assertEqual(ed.ops(), ["purify", "sdh", "styles"])
        ed.move(2, -1)
        self.assertEqual(ed.ops(), ["purify", "styles", "sdh"])
        ed.remove_at(0)
        self.assertEqual(ed.ops(), ["styles", "sdh"])
        ed.add_op("styles")  # each operation at most once
        self.assertEqual(ed.ops(), ["styles", "sdh"])

    def test_only_allowed_operations_are_offered(self):
        self.assertNotIn("extract", self.pages["process"].ops.chips)
        self.assertIn("extract", self.pages["batch"].ops.chips)
        for chips in (self.pages["batch"].ops.chips, self.pages["profiles"].ops.chips):
            self.assertEqual(set(chips), {"extract", "convert", "purify", "styles", "sdh"})


if __name__ == "__main__":
    unittest.main()
