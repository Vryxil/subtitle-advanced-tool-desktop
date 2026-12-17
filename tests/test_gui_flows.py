"""GUI logic exercised against the PySide6 test double (see tests/fakes/PySide6).

These tests verify wiring and behaviour of the pages (what gets queued, what is
written, which texts/buttons are shown). They do NOT prove that the widgets
look right or that every method exists in the real PySide6.
"""
import json
import unittest
from pathlib import Path

import support
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QSystemTrayIcon

from subtitle_advanced_tool.core.batch_manager import TrackSelector
from subtitle_advanced_tool.core.context import AppContext
from subtitle_advanced_tool.core.history import HistoryStore
from subtitle_advanced_tool.core.models import JobStatus
from subtitle_advanced_tool.core.settings import SettingsStore
from subtitle_advanced_tool.localization.translations import tr, translator
from subtitle_advanced_tool.profiles.profile_manager import ProfileManager
from subtitle_advanced_tool.ui.main_window import PAGE_ORDER, MainWindow

import PySide6
if not getattr(PySide6, "IS_FAKE", False):
    raise unittest.SkipTest("flow tests drive the PySide6 test double; with real PySide6 use test_gui_smoke_real_qt.py")

QApplication([])


class GuiCase(support.TempDirCase):
    def setUp(self):
        super().setUp()
        translator.set_language("en")
        QMessageBox.calls.clear(); QMessageBox.next_answer = QMessageBox.StandardButton.Yes
        self.runner_kw = {}
        self.ctx = AppContext(
            SettingsStore(self.tmp / "cfg" / "settings.json"),
            ProfileManager(self.tmp / "cfg" / "profiles.json", "en"),
            HistoryStore(self.tmp / "state" / "history.json"),
            support.fake_toolbox(),
        )
        self.ctx.settings.output_dir = str(self.tmp / "out")
        self.ctx.settings_store.update(output_dir=str(self.tmp / "out"), temp_dir=str(self.tmp / "work"))
        self.addCleanup(self.ctx.shutdown)
        self.win = MainWindow(self.ctx)
        self.pages = self.win.pages

    def wait(self):
        self.assertTrue(self.ctx.queue.wait_idle(10))

    def jobs(self):
        return self.ctx.queue.jobs()

    def last_box(self):
        return QMessageBox.calls[-1] if QMessageBox.calls else None


class NavigationTests(GuiCase):
    def test_sidebar_has_all_pages_translated(self):
        self.assertEqual(len(PAGE_ORDER), 7)
        texts = [self.win.sidebar.text(k) for k in PAGE_ORDER]
        self.assertEqual(texts, ["Home", "Extract subtitles", "Process subtitles", "Batch processing",
                                 "Job queue", "Profiles", "Settings"])
        self.assertEqual(self.win.sidebar.current(), "dashboard")

    def test_language_switch_retranslates_everything_live(self):
        self.ctx.settings_store.update(language="es")
        texts = [self.win.sidebar.text(k) for k in PAGE_ORDER]
        self.assertEqual(texts[0], "Inicio")
        self.assertEqual(self.pages["extract"].start.text(), tr("extract.start"))
        self.assertIn("Extraer", self.pages["extract"].start.text())
        self.ctx.settings_store.update(language="en")
        self.assertEqual(self.pages["extract"].start.text(), "Extract selected tracks")

    def test_theme_applies_stylesheet(self):
        self.ctx.settings_store.update(theme="light")
        self.assertIn("#f4f5fa", QApplication.instance().styleSheet())

    def test_no_excluded_operation_in_any_ui_text(self):
        import re
        bad = re.compile(r"s[-_ ]?fix|punct|puntuaci", re.I)
        for lang in ("en", "es"):
            translator.set_language(lang)
            self.win.retranslate()
            for page in self.pages.values():
                for _setter, key, _p in page._tr_items:
                    self.assertIsNone(bad.search(tr(key)))
            for ops in (self.pages["batch"].ops, self.pages["profiles"].ops, self.pages["process"].ops):
                for chip in ops.chips.values():
                    self.assertIsNone(bad.search(chip.text()))


class ExtractionTests(GuiCase):
    def test_probe_table_default_selection_and_start(self):
        mkv = self.write("Show - 05.mkv", "video")
        page = self.pages["extract"]
        page.add_paths([mkv])
        self.assertEqual(page.table.rowCount(), 3)  # 3 subtitle tracks (video/audio ignored)
        self.assertEqual(page.table.cell_text(0, 2), "eng")
        self.assertEqual(page.table.cell_text(0, 6), "05.ass")  # legacy naming rule
        self.assertEqual(page.episode_edit.text(), "05")
        page.start.click()
        self.wait()
        (job,) = self.jobs()
        self.assertEqual(job.status, JobStatus.COMPLETED)
        self.assertEqual(job.output, self.tmp / "out" / "05.ass")
        self.assertEqual(mkv.read_text(), "video")

    def test_multi_track_names_edit_and_collision(self):
        self.write("out/05.eng.ass", "existing")
        mkv = self.write("Show - 05.mkv")
        page = self.pages["extract"]
        page.add_paths([mkv])
        page._check_all(True)
        self.assertEqual(page.table.cell_text(0, 6), "05.eng.ass")
        item = page.table.item(1, 6)
        item.setText("spanish.srt")  # user renames the second track's output
        page.start.click(); self.wait()
        names = sorted(j.output.name for j in self.jobs() if j.status is JobStatus.COMPLETED)
        self.assertIn("05.eng (2).ass", names)  # existing file protected
        self.assertIn("spanish.srt", names)
        self.assertEqual((self.tmp / "out" / "05.eng.ass").read_text(), "existing")
        failed = [j for j in self.jobs() if j.status is JobStatus.FAILED]  # PGS track: extract works -> .sup
        self.assertEqual(failed, [])

    def test_nothing_checked_warns(self):
        page = self.pages["extract"]
        page.add_paths([self.write("a.mkv")])
        page._check_all(False)
        page.start.click()
        self.assertEqual(self.last_box()[1], "Nothing to extract")
        self.assertEqual(self.jobs(), [])

    def test_non_mkv_rejected(self):
        self.pages["extract"].add_paths([self.write("a.srt")])
        self.assertEqual(self.last_box()[1], "No MKV files")

    def test_process_after_extraction_chain(self):
        page = self.pages["extract"]
        page.add_paths([self.write("Show - 07.mkv")])
        page.after.setChecked(True)
        page.post_ops.set_ops(["sdh", "styles"])
        page.start.click(); self.wait()
        (job,) = self.jobs()
        self.assertEqual(job.status, JobStatus.COMPLETED)
        self.assertEqual(job.spec.ops, ["extract", "sdh", "styles"])
        self.assertNotIn("door slams", job.output.read_text())

    def test_probe_error_is_shown_not_crash(self):
        self.ctx.toolbox.runner.fail_on = "mkvmerge"
        page = self.pages["extract"]
        page.add_paths([self.write("a.mkv")])
        self.assertIn("Could not read", page.table_state.text())
        self.assertFalse(page.start.isEnabled())

    def test_spanish_texts(self):
        self.ctx.settings_store.update(language="es")
        page = self.pages["extract"]
        page.add_paths([self.write("a - 01.mkv")])
        self.assertIn("pista(s) de subtítulos", page.table_state.text())


class ProcessingTests(GuiCase):
    def test_processes_every_listed_file(self):
        a, b = self.write("a.ass", support.SAMPLE_ASS), self.write("b.srt", support.SAMPLE_SRT)
        page = self.pages["process"]
        page.add_paths([a, b])
        self.assertFalse(page.name_edit.isEnabled())  # custom name only for a single file
        page.ops.set_ops(["sdh", "purify"])
        page.start.click(); self.wait()
        self.assertEqual(sorted(j.output.name for j in self.jobs()), ["a.ass", "b.ass"])
        self.assertEqual(a.read_text(), support.SAMPLE_ASS)  # original untouched
        self.assertTrue(b.exists())

    def test_single_file_custom_name_and_preview_dialog(self):
        a = self.write("a.ass", support.SAMPLE_ASS)
        page = self.pages["process"]
        page.add_paths([a])
        self.assertTrue(page.name_edit.isEnabled())
        page.ops.set_ops(["purify", "sdh"])
        page.name_edit.setText("custom")
        self.assertIn("custom.ass", page.preview_label.text())
        page.b_preview.click()
        from PySide6.QtWidgets import QDialog
        self.assertTrue(QDialog.exec_calls)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir() if p.is_file()), ["a.ass"])  # nothing written
        page.start.click(); self.wait()
        self.assertEqual(self.jobs()[0].output.name, "custom.ass")

    def test_no_operations_warns(self):
        page = self.pages["process"]
        page.add_paths([self.write("a.ass", support.SAMPLE_ASS)])
        page.start.click()
        self.assertEqual(self.last_box()[1], "Nothing to process")
        self.assertEqual(self.jobs(), [])

    def test_missing_pysubs2_like_tool_reports_dependency(self):
        from subtitle_advanced_tool.core.tools import Toolbox
        self.ctx.toolbox.ffmpeg = None
        page = self.pages["process"]
        page.add_paths([self.write("a.srt", support.SAMPLE_SRT)])
        page.ops.set_ops(["convert"])
        page.start.click()
        self.assertEqual(self.last_box()[1], "Missing dependency")
        self.assertIn("ffmpeg", self.last_box()[2])
        self.assertEqual(self.jobs(), [])

    def test_profile_loads_ops_without_extract(self):
        page = self.pages["process"]
        full = next(p for p in self.ctx.profiles.list() if p.name == "Full Subtitle Processing")
        page.on_show()
        idx = page.profile_combo.findData(full.id)
        page.profile_combo.choose(idx)
        self.assertEqual(page.ops.ops(), ["purify", "styles", "sdh"])


class BatchTests(GuiCase):
    def populate(self):
        files = [self.write("Show - 02.mkv"), self.write("Show - 10.mkv"), self.write("z.srt", support.SAMPLE_SRT)]
        page = self.pages["batch"]
        page.add_paths(files)
        return page

    def test_natural_order_and_compatibility(self):
        page = self.populate()
        self.assertEqual([page.table.cell_text(r, 0) for r in range(3)], ["Show - 02.mkv", "Show - 10.mkv", "z.srt"])
        page.ops.set_ops(["extract"])
        self.assertEqual(page.table.cell_text(2, 3), "Nothing to do for this file with these operations.")
        self.assertEqual(page.table.cell_text(0, 3), "Ready")
        self.assertIn("2 ready, 1 incompatible", page.summary.text())

    def test_global_run_completes_and_failures_dont_stop_others(self):
        page = self.populate()
        page.ops.set_ops(["extract", "sdh"])
        page.start.click(); self.wait()
        done = [j for j in self.jobs() if j.status is JobStatus.COMPLETED]
        self.assertEqual(len(done), 3)  # 2 mkv + the srt (extract skipped, sdh applied)
        self.assertEqual(self.ctx.queue.summary()["failed"], 0)

    def test_individual_mode_each_file_its_own_pipeline(self):
        page = self.populate()
        page.mode.setCurrentIndex(1)
        page.table.select_rows([0])
        page.ops.set_ops(["extract"])
        page.table.select_rows([2])
        page.ops.set_ops(["convert", "sdh"])
        page.table.select_rows([0]); self.assertEqual(page.ops.ops(), ["extract"])
        page.table.select_rows([2]); self.assertEqual(page.ops.ops(), ["convert", "sdh"])
        self.assertEqual(page.items[1].ops, [])  # untouched file has no pipeline -> reported incompatible
        self.assertEqual(page.table.cell_text(1, 3), "No operations selected.")
        page.start.click(); self.wait()
        self.assertEqual(sorted(j.spec.source.name for j in self.jobs()), ["Show - 02.mkv", "z.srt"])

    def test_switching_mode_keeps_global_pipeline(self):
        page = self.populate()
        page.ops.set_ops(["extract", "purify"])
        page.mode.setCurrentIndex(1)
        page.mode.setCurrentIndex(0)
        self.assertEqual(page.ops.ops(), ["extract", "purify"])

    def test_profile_applied_and_selector(self):
        page = self.populate()
        prof = self.ctx.profiles.create("Spa", ["extract"], TrackSelector("language", ["spa"]), "@source")
        page.apply_profile(prof.id)
        self.assertEqual(page.ops.ops(), ["extract"])
        self.assertEqual(page.selector.selector().languages, ["spa"])
        self.assertEqual(page.output.value(), "@source")
        page.start.click(); self.wait()
        outs = [j.output for j in self.jobs() if j.status is JobStatus.COMPLETED]
        self.assertTrue(all(o.parent == self.tmp for o in outs))
        self.assertTrue(all(o.suffix == ".srt" for o in outs))  # spanish track is SubRip

    def test_planning_failure_appears_as_failed_job_and_dialog(self):
        page = self.pages["batch"]
        page.add_paths([self.write("a.mkv")])
        page.selector.set_selector(TrackSelector("language", ["fra"]))
        page.ops.set_ops(["extract"])
        page.start.click(); self.wait()
        (job,) = self.jobs()
        self.assertEqual(job.status, JobStatus.FAILED)
        self.assertEqual(self.last_box()[1], "Some files need attention")

    def test_recursive_scan_and_unsupported_notice(self):
        self.write("root/sub/deep.ass", support.SAMPLE_ASS); self.write("root/top.mkv"); self.write("root/readme.txt")
        page = self.pages["batch"]
        page.recursive.setChecked(True)
        page.add_paths([self.tmp / "root"])
        self.assertEqual(page.table.rowCount(), 2)


class QueueTests(GuiCase):
    def test_rows_status_and_retry(self):
        self.ctx.toolbox.runner.fail_on = "-map"
        mkv = self.write("Show - 03.mkv")
        page = self.pages["batch"]
        page.add_paths([mkv]); page.ops.set_ops(["extract"])
        page.start.click(); self.wait()
        q = self.pages["queue"]
        self.assertEqual(q.table.rowCount(), 1)
        self.assertEqual(q.table.cell_text(0, 3), "Failed")
        q.table.select_rows([0])
        self.assertIn("Error:", q.detail.toPlainText())
        self.ctx.toolbox.runner.fail_on = None
        q.b_retry_failed.click(); self.wait()
        self.assertEqual(q.table.cell_text(0, 3), "Completed")
        self.assertEqual(q.table.cell_text(0, 5), "03.ass")
        self.assertIn("1 of 1 finished", q.overall_label.text())
        self.assertEqual(q.overall.value(), 100)

    def test_indeterminate_progress_is_not_fabricated(self):
        import threading
        gate = threading.Event()
        self.ctx.toolbox.runner.delay_event = gate
        mkv = self.write("a.mkv")
        page = self.pages["extract"]; page.add_paths([mkv]); page.start.click()
        import time
        for _ in range(200):
            job = self.jobs()[0] if self.jobs() else None
            if job and job.status is JobStatus.EXTRACTING:
                break
            time.sleep(0.01)
        self.assertIsNone(job.progress)
        bar = self.pages["queue"].table.cellWidget(0, 4)
        self.assertEqual((bar.minimum(), bar.maximum()), (0, 0))  # busy indicator
        gate.set(); self.wait()

    def test_cancel_pending_and_clear_finished(self):
        import threading
        gate = threading.Event()
        self.ctx.toolbox.runner.delay_event = gate
        page = self.pages["batch"]
        page.add_paths([self.write(f"Show - 0{i}.mkv") for i in range(1, 6)]); page.ops.set_ops(["extract"])
        page.start.click()
        q = self.pages["queue"]
        q.b_cancel_pending.click()
        gate.set(); self.wait()
        s = self.ctx.queue.summary()
        self.assertGreaterEqual(s["cancelled"], 1)
        self.assertEqual(q.table.rowCount(), 5)
        q.b_clear.click()
        self.assertEqual(q.table.rowCount(), 0)

    def test_notification_when_batch_finishes(self):
        QSystemTrayIcon.available = True
        self.addCleanup(setattr, QSystemTrayIcon, "available", False)
        QSystemTrayIcon.messages.clear()
        page = self.pages["process"]; page.add_paths([self.write("a.ass", support.SAMPLE_ASS)]); page.ops.set_ops(["purify"])
        page.start.click(); self.wait()
        self.assertTrue(QSystemTrayIcon.messages)
        self.assertIn("1 completed", QSystemTrayIcon.messages[-1][1])
        self.assertEqual(self.win.toasts.history[-1][0], "success")
        self.ctx.settings_store.update(notifications=False)
        QSystemTrayIcon.messages.clear()
        shown = len(self.win.toasts.history)
        page.start.click(); self.wait()
        self.assertEqual(QSystemTrayIcon.messages, [])
        self.assertEqual(len(self.win.toasts.history), shown)  # notifications off: no toast either

    def test_dashboard_shows_history(self):
        page = self.pages["process"]; page.add_paths([self.write("a.ass", support.SAMPLE_ASS)]); page.ops.set_ops(["purify"])
        page.start.click(); self.wait()
        dash = self.pages["dashboard"]
        dash.refresh()
        self.assertEqual(dash.stats[1].value.text(), "1")
        self.assertEqual(dash.table.cell_text(0, 2), "Completed")

    def test_close_while_busy_asks_and_can_cancel_close(self):
        import threading
        gate = threading.Event(); self.ctx.toolbox.runner.delay_event = gate
        self.addCleanup(gate.set)
        page = self.pages["extract"]; page.add_paths([self.write("a.mkv")]); page.start.click()
        class Ev:
            accepted = None
            def accept(self): self.accepted = True
            def ignore(self): self.accepted = False
        QMessageBox.next_answer = QMessageBox.StandardButton.No
        ev = Ev(); self.win.closeEvent(ev)
        self.assertFalse(ev.accepted)
        QMessageBox.next_answer = QMessageBox.StandardButton.Yes
        ev = Ev(); self.win.closeEvent(ev)
        self.assertTrue(ev.accepted)


class ProfilesAndSettingsTests(GuiCase):
    def test_profile_crud_via_page(self):
        page = self.pages["profiles"]
        self.assertEqual(page.list.count(), 4)
        page.b_new.click()
        self.assertEqual(page.list.count(), 5)
        page.name.setText("Mine")
        page.ops.set_ops(["purify", "sdh"])
        page.b_save.click()
        self.assertEqual(page.status.text(), "Profile saved.")
        self.assertIn("Mine", page.list.texts())
        page.b_dup.click()
        self.assertEqual(page.list.count(), 6)
        page.b_del.click()  # confirm answers Yes
        self.assertEqual(page.list.count(), 5)
        reloaded = ProfileManager(self.tmp / "cfg" / "profiles.json")
        self.assertEqual(len(reloaded.list()), 5)

    def test_invalid_profile_name_is_rejected_with_dialog(self):
        page = self.pages["profiles"]
        page.name.setText("   ")
        page.b_save.click()
        self.assertEqual(self.last_box()[1], "Invalid profile")

    def test_apply_profile_goes_to_batch(self):
        page = self.pages["profiles"]
        page.list.setCurrentRow(1)  # SDH Cleanup
        page.b_apply.click()
        self.assertEqual(self.pages["batch"].ops.ops(), ["sdh"])
        self.assertEqual(self.win.stack.currentIndex(), 3)
        self.assertEqual(self.win.sidebar.current(), "batch")

    def test_settings_persist(self):
        s = self.pages["settings"]
        s.parallel.setValue(3)
        s.recursive.setChecked(True)
        s.output_dir.type_text(str(self.tmp / "elsewhere"))
        again = SettingsStore(self.tmp / "cfg" / "settings.json").load()
        self.assertEqual((again.parallel_jobs, again.recursive_scan, again.output_dir),
                         (3, True, str(self.tmp / "elsewhere")))

    def test_dependency_table_lists_install_hint_for_missing(self):
        self.ctx.toolbox.mkvmerge = None
        s = self.pages["settings"]; s.refresh_deps()
        rows = {s.deps.cell_text(r, 0): s.deps.cell_text(r, 1) for r in range(s.deps.rowCount())}
        self.assertIn("mkvtoolnix-cli", rows["mkvmerge"])
        self.assertEqual(rows["ffmpeg"], "Found")


if __name__ == "__main__":
    unittest.main()
