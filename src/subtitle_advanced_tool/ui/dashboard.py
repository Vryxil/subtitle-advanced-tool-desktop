"""Home: drag & drop entry point, quick actions, counters and recent jobs."""

from __future__ import annotations

import time

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..localization.translations import tr
from ..utils.dependencies import missing_dependencies
from .common import Page, pipeline_text
from .components.dropzone import DropZone
from .components.empty_state import EmptyState
from .components.quick_card import QuickCard
from .components.stat_tile import StatTile
from .intents import QUICK_ACTIONS


class DashboardPage(Page):
    files_dropped = Signal(object)  # list[Path]  (routed by the main window)
    browse_files = Signal()
    browse_folder = Signal()
    quick_action = Signal(str)  # QuickAction.key

    def __init__(self, ctx, bridge) -> None:
        super().__init__(ctx)
        self.deps_banner = QLabel()
        self.deps_banner.setObjectName("Banner")
        self.deps_banner.setWordWrap(True)
        self.deps_banner.setContentsMargins(14, 10, 14, 10)

        self.drop = DropZone()
        self.drop.paths_dropped.connect(self.files_dropped.emit)
        self.drop.browse_files.connect(self.browse_files.emit)
        self.drop.browse_folder.connect(self.browse_folder.emit)

        self.quick_title = QLabel()
        self.quick_title.setObjectName("H2")
        grid = QGridLayout()
        grid.setSpacing(12)
        self.quick_cards: dict[str, QuickCard] = {}
        for i, qa in enumerate(QUICK_ACTIONS):
            card = QuickCard(qa.icon)
            card.clicked.connect(lambda _c=False, k=qa.key: self.quick_action.emit(k))
            self.quick_cards[qa.key] = card
            grid.addWidget(card, i // 2, i % 2)  # 2 columns: stays readable on small windows

        self.stats = [StatTile() for _ in range(4)]
        stats = QHBoxLayout()
        stats.setSpacing(12)
        for t in self.stats:
            stats.addWidget(t)

        self.recent_title = QLabel()
        self.recent_title.setObjectName("H2")
        self.b_queue = self.button("activity.open_queue")
        self.b_queue.setObjectName("Ghost")
        self.b_queue.clicked.connect(lambda: self.navigate.emit("queue"))
        recent_head = QHBoxLayout()
        recent_head.addWidget(self.recent_title, 1)
        recent_head.addWidget(self.b_queue)
        self.empty = EmptyState("queue")
        self.table = QTableWidget(0, 5)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setMinimumHeight(220)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

        self.content.addLayout(self.header("home.title", "home.subtitle"))
        self.content.addWidget(self.deps_banner)
        self.content.addWidget(self.drop)
        self.content.addWidget(self.quick_title)
        self.content.addLayout(grid)
        self.content.addLayout(stats)
        self.content.addLayout(recent_head)
        self.content.addWidget(self.empty)
        self.content.addWidget(self.table)
        self.content.addStretch(1)

        self.bind(self.quick_title.setText, "quick.title")
        self.bind(self.recent_title.setText, "dash.recent")
        self._texts()
        bridge.job_event.connect(lambda _e, _i: self.refresh())
        self.refresh()

    def _texts(self) -> None:
        self.drop.set_texts(tr("drop.title"), tr("drop.subtitle"), tr("common.add_files"), tr("common.add_folder"))
        for qa in QUICK_ACTIONS:
            self.quick_cards[qa.key].set_texts(tr(qa.title_key), tr(qa.text_key))
        self.empty.set_texts(tr("dash.empty"))
        keys = ["dash.col_file", "dash.col_ops", "dash.col_status", "dash.col_output", "dash.col_time"]
        self.table.setHorizontalHeaderLabels([tr(k) for k in keys])

    def retranslate(self) -> None:
        super().retranslate()
        self._texts()
        self.refresh()

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        counts = self.ctx.history.counts()
        s = self.ctx.queue.summary()
        for tile, value, key in zip(self.stats, (counts["total"], counts["completed"], counts["failed"], s["pending"] + s["running"]),
                                    ("dash.stat_total", "dash.stat_completed", "dash.stat_failed", "dash.stat_running")):
            tile.set(value, tr(key))
        missing = missing_dependencies(self.ctx.toolbox)
        self.deps_banner.setVisible(bool(missing))
        if missing:
            self.deps_banner.setText(tr("dash.missing_deps", names=", ".join(d.name for d in missing)))
        recent = self.ctx.history.recent(10)
        self.empty.setVisible(not recent)
        self.table.setVisible(bool(recent))
        self.table.setRowCount(0)
        for r in recent:
            row = self.table.rowCount()
            self.table.insertRow(row)
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(r.get("time", 0)))
            ops = pipeline_text([o for o in r.get("ops", []) if o in ("extract", "convert", "purify", "styles", "sdh")])
            for col, text in enumerate((r.get("name", ""), ops, tr(f"status.{r.get('status', 'failed')}"),
                                        r.get("output", "").rsplit("/", 1)[-1], when)):
                self.table.setItem(row, col, QTableWidgetItem(text))
