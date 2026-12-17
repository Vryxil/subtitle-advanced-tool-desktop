"""Smoke test against the REAL PySide6 (offscreen). Skipped when PySide6 is absent.

Run it on a machine with PySide6 installed:
    QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p "test_gui_smoke_real_qt.py" -v
It checks that every page builds with the real Qt API, that the language can be
switched live and that closing the window shuts the job queue down.
"""
import os
import unittest

import support  # noqa: F401  (sets sys.path)

try:
    import PySide6
    REAL = not getattr(PySide6, "IS_FAKE", False)
except ImportError:
    REAL = False


@unittest.skipUnless(REAL, "real PySide6 not installed")
class RealQtSmoke(support.TempDirCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_window_builds_switches_language_and_closes(self):
        from subtitle_advanced_tool.core.context import AppContext
        from subtitle_advanced_tool.core.history import HistoryStore
        from subtitle_advanced_tool.core.settings import SettingsStore
        from subtitle_advanced_tool.profiles.profile_manager import ProfileManager
        from subtitle_advanced_tool.ui.main_window import MainWindow
        ctx = AppContext(SettingsStore(self.tmp / "s.json"), ProfileManager(self.tmp / "p.json", "en"),
                         HistoryStore(self.tmp / "h.json"), support.fake_toolbox())
        win = MainWindow(ctx)
        win.show()
        from subtitle_advanced_tool.ui.main_window import PAGE_ORDER
        self.assertEqual(len(win.sidebar.entries), 7)
        for key in PAGE_ORDER:
            win.go(key)
            self.app.processEvents()
            self.assertEqual(win.sidebar.current(), key)
        win.resize(820, 560)  # smallest supported size: sidebar collapses, pages scroll
        self.app.processEvents()
        self.assertTrue(win.sidebar.is_collapsed())
        win.resize(1300, 800)
        win.toasts.show("info", "hello")
        self.app.processEvents()
        ctx.settings_store.update(language="es")
        self.app.processEvents()
        self.assertEqual(win.sidebar.text("dashboard"), "Inicio")
        ctx.settings_store.update(language="en", theme="light")
        win.grab()  # renders every visible widget with the real style sheet
        self.assertTrue(win.close())
        self.assertFalse(ctx.queue.is_busy())


if __name__ == "__main__":
    unittest.main()
