"""Batch processing: many files, one global pipeline or one pipeline per file."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..core.batch_manager import BatchItem, BatchPlan, ConfigMode, TrackSelector, scan_inputs
from ..core.operations import InputKind, classify_path, resolve_ops_for_input
from ..localization.translations import tr
from ..workers.tasks import run_task
from .components.card import Card
from .components.collapsible import CollapsibleSection
from .common import (
    DropArea,
    OpSequenceEditor,
    OutputDirWidget,
    Page,
    pick_files,
    pick_folder,
    pipeline_text,
    submit_built,
    warn,
    info,
    TrackSelectorWidget,
)

COL_FILE, COL_TYPE, COL_PIPE, COL_STATE = range(4)


class BatchPage(Page):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.items: list[BatchItem] = []
        self._loading = False
        self._global_ops: list[str] = []
        self._was_individual = False

        self.table = QTableWidget(0, 4)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(COL_PIPE, QHeaderView.ResizeMode.Stretch)
        self.drop = DropArea(self.table)
        self.drop.paths_dropped.connect(self.add_paths)
        self.b_add = self.button("common.add_files")
        self.b_folder = self.button("common.add_folder")
        self.b_remove = self.button("common.remove_selected")
        self.b_clear = self.button("common.clear")
        self.recursive = QCheckBox()
        self.recursive.setChecked(ctx.settings.recursive_scan)
        buttons = QHBoxLayout()
        for w in (self.b_add, self.b_folder, self.b_remove, self.b_clear):
            buttons.addWidget(w)
        buttons.addStretch(1)
        buttons.addWidget(self.recursive)

        self.mode = QComboBox()
        self.mode_hint = QLabel()
        self.mode_hint.setObjectName("Muted")
        self.mode_hint.setWordWrap(True)
        self.profile_label = QLabel()
        self.profile_combo = QComboBox()
        top = QHBoxLayout()
        top.addWidget(self.mode, 1); top.addWidget(self.profile_label); top.addWidget(self.profile_combo, 1)
        self.ops = OpSequenceEditor()
        self.selector = TrackSelectorWidget()
        self.output = OutputDirWidget(ctx)
        self.summary = QLabel()
        self.summary.setObjectName("Muted")
        self.g_cfg = Card()
        self.g_cfg.add_layout(top); self.g_cfg.add(self.mode_hint); self.g_cfg.add(self.ops)
        self.g_adv = CollapsibleSection()  # advanced: track selection and output folder
        self.g_adv.add(self.selector); self.g_adv.add(self.output)

        self.start = self.button("batch.start", primary=True)
        end = QHBoxLayout(); end.addWidget(self.summary, 1); end.addWidget(self.start)

        self.table.setMinimumHeight(190)
        self.drop.setMinimumHeight(220)
        self.content.addLayout(self.header("batch.title", "batch.subtitle"))
        self.content.addWidget(self.drop)
        self.content.addLayout(buttons)
        self.content.addWidget(self.g_cfg)
        self.content.addWidget(self.g_adv)
        self.content.addLayout(end)
        self.content.addStretch(1)

        self.bind(self.drop.hint.setText, "batch.empty")
        self.bind(self.g_cfg.set_title, "batch.config")
        self.bind(self.g_adv.set_title, "adv.title")
        self.bind(self.recursive.setText, "batch.recursive")
        self.bind(self.profile_label.setText, "batch.profile")
        self._fill_static()

        self.b_add.clicked.connect(self._pick_files)
        self.b_folder.clicked.connect(self._pick_folder)
        self.b_remove.clicked.connect(self._remove_selected)
        self.b_clear.clicked.connect(self._clear)
        self.mode.currentIndexChanged.connect(self._mode_changed)
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.ops.changed.connect(self._ops_changed)
        self.selector.changed.connect(self._selector_changed)
        self.output.changed.connect(lambda: self._refresh_table())
        self.profile_combo.activated.connect(self._profile_chosen)
        self.start.clicked.connect(self._start)
        self._refresh_table()

    # ----------------------------------------------------------------- i18n
    def _fill_static(self) -> None:
        cur = max(0, self.mode.currentIndex())
        self.mode.blockSignals(True)
        self.mode.clear()
        self.mode.addItem(tr("batch.mode_global"), ConfigMode.GLOBAL)
        self.mode.addItem(tr("batch.mode_individual"), ConfigMode.INDIVIDUAL)
        self.mode.setCurrentIndex(cur)
        self.mode.blockSignals(False)
        self.table.setHorizontalHeaderLabels(
            [tr("batch.col_file"), tr("batch.col_type"), tr("batch.col_pipeline"), tr("batch.col_status")]
        )
        self._fill_profiles()
        self._update_hint()

    def _fill_profiles(self) -> None:
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        self.profile_combo.addItem(tr("batch.choose_profile"), None)
        for p in self.ctx.profiles.list():
            self.profile_combo.addItem(p.name, p.id)
        self.profile_combo.blockSignals(False)

    def retranslate(self) -> None:
        super().retranslate()
        self._fill_static()
        for w in (self.ops, self.selector, self.output):
            w.retranslate()
        self._refresh_table()

    def on_show(self) -> None:
        self._fill_profiles()

    # ---------------------------------------------------------------- state
    def is_individual(self) -> bool:
        return self.mode.currentData() is ConfigMode.INDIVIDUAL

    def _update_hint(self) -> None:
        self.mode_hint.setText(tr("batch.mode_individual_hint" if self.is_individual() else "batch.mode_global_hint"))

    def _selected_rows(self) -> list[int]:
        return sorted({i.row() for i in self.table.selectedItems()})

    def _mode_changed(self, *_a) -> None:
        individual = self.is_individual()
        self._update_hint()
        self._loading = True
        try:
            if individual and not self._was_individual:
                self._global_ops = self.ops.ops()  # keep the global pipeline while editing per file
            elif not individual and self._was_individual:
                self.ops.set_enabled_editing(True)
                self.ops.set_ops(self._global_ops)
        finally:
            self._loading = False
        self._was_individual = individual
        self._selection_changed()
        self._refresh_table()

    def _selection_changed(self) -> None:
        if not self.is_individual():
            return
        rows = self._selected_rows()
        self._loading = True
        try:
            self.ops.set_enabled_editing(bool(rows))
            if rows:
                self.ops.set_ops(self.items[rows[0]].ops or [])
                self.selector.set_selector(self.items[rows[0]].selector or TrackSelector())
            else:
                self.ops.set_ops([])
        finally:
            self._loading = False

    def _ops_changed(self) -> None:
        if self._loading:
            return
        if self.is_individual():
            for row in self._selected_rows():
                self.items[row].ops = self.ops.ops()
        self._refresh_table()

    def _selector_changed(self) -> None:
        if self._loading:
            return
        if self.is_individual():
            for row in self._selected_rows():
                self.items[row].selector = self.selector.selector()
        self._refresh_table()

    def _profile_chosen(self, index: int) -> None:
        pid = self.profile_combo.itemData(index)
        profile = self.ctx.profiles.get(pid) if pid else None
        if profile is None:
            return
        self.apply_profile(profile.id)

    def apply_profile(self, profile_id: str) -> None:
        """Put a profile's pipeline into the batch (global, or the selected files)."""
        profile = self.ctx.profiles.get(profile_id)
        if profile is None:
            return
        self._loading = True
        try:
            if self.is_individual():
                rows = self._selected_rows()
                for row in rows:
                    self.items[row].ops = list(profile.ops)
                    self.items[row].selector = TrackSelector(profile.selector.mode, list(profile.selector.languages))
                if rows:
                    self.ops.set_ops(profile.ops)
            else:
                self.ops.set_ops(profile.ops)
            self.selector.set_selector(profile.selector)
            self.output.set_value(profile.output_dir)
        finally:
            self._loading = False
        self._refresh_table()

    # ---------------------------------------------------------------- files
    def _pick_files(self) -> None:
        self.add_paths(pick_files(self, "batch.pick_title", "batch.pick_filter"))

    def _pick_folder(self) -> None:
        folder = pick_folder(self)
        if folder:
            self.add_paths([folder])

    def add_paths(self, paths: list[Path]) -> None:
        s = self.ctx.settings
        found = scan_inputs(paths, self.recursive.isChecked(), s.legacy_sort_order)
        if found.skipped:
            info(self, "batch.unsupported_title", tr("batch.unsupported_text", n=len(found.skipped)))
        known = {i.path for i in self.items}
        for p in found.files:
            if p not in known:
                self.items.append(BatchItem(p, ops=[], selector=None))
        self._refresh_table()

    def _remove_selected(self) -> None:
        for row in reversed(self._selected_rows()):
            del self.items[row]
        self._refresh_table()

    def _clear(self) -> None:
        self.items.clear()
        self._refresh_table()

    # ---------------------------------------------------------------- table
    def _effective_ops(self, item: BatchItem) -> list[str]:
        return list(item.ops or []) if self.is_individual() else self.ops.ops()

    def _refresh_table(self) -> None:
        self.g_adv.set_summary(tr("adv.summary_output", where=self.output.kind.currentText()))
        keep = self._selected_rows()
        self.table.setRowCount(0)
        ready = bad = 0
        for item in self.items:
            ops = self._effective_ops(item)
            res = resolve_ops_for_input(item.kind, ops, item.path.suffix)
            row = self.table.rowCount()
            self.table.insertRow(row)
            state = tr("batch.ready") if res.compatible else "; ".join(m.text() for m in res.issues)
            ready, bad = (ready + 1, bad) if res.compatible else (ready, bad + 1)
            ext = item.path.suffix.upper().lstrip(".")
            for col, text in ((COL_FILE, item.path.name), (COL_TYPE, ext), (COL_PIPE, pipeline_text(res.ops or ops)),
                              (COL_STATE, state)):
                cell = QTableWidgetItem(text)
                cell.setToolTip(str(item.path) if col == COL_FILE else text)
                if col == COL_STATE:
                    if not res.compatible:
                        cell.setForeground(QBrush(QColor("#f87171")))
                self.table.setItem(row, col, cell)
        self.drop.hint.setVisible(not self.items)
        self.table.setVisible(bool(self.items))
        self.summary.setText(tr("batch.summary", total=len(self.items), ready=ready, bad=bad) if self.items else "")
        self.b_remove.setEnabled(bool(self.items))
        self.b_clear.setEnabled(bool(self.items))
        self.start.setEnabled(ready > 0)
        for row in keep:
            if row < self.table.rowCount():
                self.table.selectRow(row)

    # ---------------------------------------------------------------- start
    def build_plan(self) -> BatchPlan:
        mode = ConfigMode.INDIVIDUAL if self.is_individual() else ConfigMode.GLOBAL
        return BatchPlan(mode, self.ops.ops(), self.selector.selector(), self.output.value(), list(self.items))

    def _start(self) -> None:
        if not self.items:
            warn(self, "batch.nothing_title", tr("batch.nothing_text"))
            return
        plan = self.build_plan()
        self.start.setEnabled(False)  # probing MKV files may take a moment: do it off the GUI thread

        def done(built) -> None:
            self.start.setEnabled(True)
            if submit_built(self, self.ctx, built):
                self.navigate.emit("queue")

        def failed(exc: BaseException) -> None:
            self.start.setEnabled(True)
            msg = getattr(exc, "msg", None)
            warn(self, "common.error", msg.text() if msg is not None else str(exc))

        run_task(lambda: self.ctx.build(plan), done, failed)
