"""Main window: sidebar navigation, pages, activity bar, toasts, safe shutdown.

Only wiring lives here; decisions (routing of dropped files, quick actions,
activity state) are Qt-free and live in ``intents.py`` / ``activity.py``.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME
from ..localization.translations import resolve_language, tr, translator
from ..utils.paths import icons_dir
from ..workers.qt_bridge import QueueBridge
from .activity import build_activity_state
from .batch_page import BatchPage
from .common import confirm
from .components.activity_bar import ActivityBar
from .components.sidebar import Sidebar
from .components.toast import ToastManager
from .dashboard import DashboardPage
from .extraction_page import ExtractionPage
from .intents import QUICK_ACTIONS, route_paths
from .processing_page import ProcessingPage
from .profiles_page import ProfilesPage
from .queue_page import QueuePage
from .settings_page import SettingsPage
from .theme import detect_font, stylesheet

# (section translation key | None, [(page key, translation key, icon)])
NAV_SECTIONS = [
    (None, [("dashboard", "nav.dashboard", "home")]),
    ("nav.group_tools", [("extract", "nav.extract", "extract"), ("process", "nav.process", "process"),
                         ("batch", "nav.batch", "batch")]),
    ("nav.group_manage", [("queue", "nav.queue", "queue"), ("profiles", "nav.profiles", "profiles")]),
]
SETTINGS_ITEM = ("settings", "nav.settings", "settings")
PAGE_ORDER = ["dashboard", "extract", "process", "batch", "queue", "profiles", "settings"]
NARROW_WIDTH = 980  # below this the sidebar collapses to icons (unless the user chose otherwise)


class MainWindow(QMainWindow):
    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        self.resize(1240, 800)
        self.setMinimumSize(820, 560)
        self.setWindowIcon(QIcon(str(icons_dir() / "subtitle-advanced-tool.svg")))
        self._was_busy = False
        self._applied_theme = None
        self._user_collapsed: bool | None = None  # None: follow the window width
        self._tray: QSystemTrayIcon | None = None

        self.bridge = QueueBridge(ctx.queue)
        self.pages = {
            "dashboard": DashboardPage(ctx, self.bridge),
            "extract": ExtractionPage(ctx),
            "process": ProcessingPage(ctx),
            "batch": BatchPage(ctx),
            "queue": QueuePage(ctx, self.bridge),
            "profiles": ProfilesPage(ctx),
            "settings": SettingsPage(ctx),
        }
        self.stack = QStackedWidget()
        for key in PAGE_ORDER:
            self.stack.addWidget(self.pages[key])
            self.pages[key].navigate.connect(self.go)
        self.pages["profiles"].apply_requested = self._apply_profile

        self.sidebar = Sidebar("subtitle-advanced-tool", APP_NAME)
        for section, items in NAV_SECTIONS:
            if section:
                self.sidebar.add_section(section)
            for key, tkey, icon_name in items:
                self.sidebar.add_item(key, tkey, icon_name)
        self.sidebar.add_item(*SETTINGS_ITEM, bottom=True)
        self.sidebar.selected.connect(self._selected)
        self.sidebar.collapse_toggled.connect(self._collapse_toggled)

        self.activity = ActivityBar()
        self.activity.open_queue.connect(lambda: self.go("queue"))

        right = QWidget()
        col = QVBoxLayout(right)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        col.addWidget(self.stack, 1)
        col.addWidget(self.activity)
        central = QWidget()
        lay = QHBoxLayout(central)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self.sidebar)
        lay.addWidget(right, 1)
        self.setCentralWidget(central)
        self.toasts = ToastManager(self, bottom_inset=lambda: self.activity.height())

        dash = self.pages["dashboard"]
        dash.files_dropped.connect(self.handle_drop)
        dash.browse_files.connect(self._browse_files)
        dash.browse_folder.connect(self._browse_folder)
        dash.quick_action.connect(self.run_quick_action)

        self.bridge.job_event.connect(self._on_job_event)
        translator.add_listener(lambda _lang: self.retranslate())
        ctx.settings_store.add_listener(self._settings_changed)

        self._apply_theme()
        self.retranslate()
        self.sidebar.set_current("dashboard", emit=True)
        self._update_activity()
        self._auto_collapse()

    # -------------------------------------------------------------- navigation
    def go(self, key: str) -> None:
        if key in self.pages:
            self.sidebar.set_current(key)
            self._selected(key)

    def _selected(self, key: str) -> None:
        self.stack.setCurrentIndex(PAGE_ORDER.index(key))
        self.sidebar.set_current(key)
        self.pages[key].on_show()

    def _apply_profile(self, profile_id: str) -> None:
        self.pages["batch"].apply_profile(profile_id)
        self.go("batch")

    # ---------------------------------------------------- drop & quick actions
    def handle_drop(self, paths: list[Path]) -> None:
        s = self.ctx.settings
        decision = route_paths(list(paths), s.recursive_scan, s.legacy_sort_order)
        if decision.target is None:
            self.toasts.show("warning", tr("route.none"),
                             tr("route.unsupported", n=decision.unsupported) if decision.unsupported else "")
            return
        self.pages[decision.target].add_paths(decision.paths)
        self.go(decision.target)
        self.toasts.show("info", tr("route.sent", n=len(decision.paths), tool=self.sidebar.text(decision.target)),
                         tr("route.unsupported", n=decision.unsupported) if decision.unsupported else "", ms=4000)

    def run_quick_action(self, key: str) -> None:
        action = next((a for a in QUICK_ACTIONS if a.key == key), None)
        if action is None:
            return
        page = self.pages[action.target]
        if action.ops:
            page.set_pipeline(list(action.ops))
        self.go(action.target)

    def _browse_files(self) -> None:
        from .common import pick_files
        self.handle_drop(pick_files(self, "home.pick_title", "home.pick_filter"))

    def _browse_folder(self) -> None:
        from .common import pick_folder
        folder = pick_folder(self)
        if folder:
            self.handle_drop([folder])

    # -------------------------------------------------------------- language/theme
    def retranslate(self) -> None:
        self.setWindowTitle(APP_NAME)
        self.sidebar.retranslate()
        self.activity.retranslate()
        for page in self.pages.values():
            page.retranslate()
        self._update_activity()

    def _settings_changed(self, settings) -> None:
        wanted = resolve_language(settings.language)
        if wanted != translator.language:
            translator.set_language(wanted)  # listeners retranslate every page
        self._apply_theme()

    def _apply_theme(self) -> None:
        theme = self.ctx.settings.theme
        if theme != self._applied_theme:
            app = QApplication.instance()
            if app is not None:
                app.setStyleSheet(stylesheet(theme, detect_font()))
            self._applied_theme = theme

    # ------------------------------------------------------------ responsiveness
    def _collapse_toggled(self, by_user: bool) -> None:
        if by_user:
            self._user_collapsed = self.sidebar.is_collapsed()

    def _auto_collapse(self) -> None:
        if self._user_collapsed is None:
            self.sidebar.set_collapsed(self.width() < NARROW_WIDTH)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().resizeEvent(event)
        self.on_resized()

    def on_resized(self) -> None:
        self._auto_collapse()
        self.toasts.reposition()

    # ------------------------------------------------------------ activity/notify
    def _on_job_event(self, event: str, _job_id: str) -> None:
        self._update_activity()
        busy = self.ctx.queue.is_busy()
        if self._was_busy and not busy:
            self._notify_finished()
        self._was_busy = busy

    def _update_activity(self) -> None:
        q = self.ctx.queue
        summary = q.summary()
        self.activity.apply(build_activity_state(summary, q.jobs()))
        self.sidebar.set_badge("queue", summary["pending"] + summary["running"])

    def _notify_finished(self) -> None:
        s = self.ctx.queue.summary()
        if s["failed"]:
            self.activity.log_panel.setVisible(True)  # show what went wrong, without a modal
        if not self.ctx.settings.notifications:
            return
        text = tr("notify.finished", completed=s["completed"], failed=s["failed"], cancelled=s["cancelled"])
        self.toasts.show("error" if s["failed"] else "success",
                         tr("toast.batch_failed" if s["failed"] else "toast.batch_ok"), text)
        if QSystemTrayIcon.isSystemTrayAvailable():
            if self._tray is None:
                self._tray = QSystemTrayIcon(self.windowIcon(), self)
            self._tray.show()
            self._tray.showMessage(tr("notify.title"), text, QSystemTrayIcon.MessageIcon.Information, 8000)
        if not self.isActiveWindow():
            QApplication.alert(self)

    # ------------------------------------------------------------------ closing
    def closeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.ctx.queue.is_busy() and self.ctx.settings.confirm_exit_while_busy:
            if not confirm(self, "exit.title", tr("exit.text")):
                event.ignore()
                return
        self.ctx.shutdown()  # cancels running jobs; temp dirs are removed by each pipeline
        if self._tray is not None:
            self._tray.hide()
        event.accept()
