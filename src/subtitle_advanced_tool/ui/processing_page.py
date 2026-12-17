"""Process existing subtitle files (.srt .vtt .ssa .ass) with chained operations."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)

from ..core.batch_manager import BatchItem, BatchPlan, ConfigMode, build_jobs, resolve_output_dir, scan_inputs
from ..core.file_manager import preview_destination, finalize_name
from ..core.operations import OP_CONVERT, PROCESSING_OPS, InputKind, classify_path, resolve_ops_for_input
from ..core.subtitle_processing import preview_pipeline
from ..localization.translations import tr
from ..workers.tasks import run_task
from .common import (
    DropArea,
    OpSequenceEditor,
    OutputDirWidget,
    Page,
    ensure_tools,
    human_size,
    info,
    pick_files,
    pick_folder,
    pipeline_text,
    submit_built,
    warn,
)
from .components.card import Card
from .components.collapsible import CollapsibleSection
from .dialogs.preview_dialog import PreviewDialog

PROCESS_OPS = (OP_CONVERT,) + PROCESSING_OPS


class ProcessingPage(Page):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.files = QListWidget()
        self.files.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.drop = DropArea(self.files)
        self.drop.paths_dropped.connect(self.add_paths)
        self.b_add = self.button("common.add_files")
        self.b_folder = self.button("common.add_folder")
        self.b_remove = self.button("common.remove_selected")
        self.b_clear = self.button("common.clear")
        buttons = QHBoxLayout()
        for b in (self.b_add, self.b_folder, self.b_remove, self.b_clear):
            buttons.addWidget(b)
        buttons.addStretch(1)

        self.file_info = QLabel()
        self.file_info.setObjectName("Muted")
        self.file_info.setWordWrap(True)
        self.g_info = Card()
        self.g_info.add(self.file_info)

        self.ops = OpSequenceEditor(PROCESS_OPS)
        self.note = QLabel()
        self.note.setObjectName("Muted")
        self.note.setWordWrap(True)
        self.profile_label = QLabel()
        self.profile_combo = QComboBox()
        prof = QHBoxLayout()
        prof.addWidget(self.profile_label); prof.addWidget(self.profile_combo, 1)
        self.g_ops = Card()
        self.g_ops.add_layout(prof); self.g_ops.add(self.ops); self.g_ops.add(self.note)

        # Secondary choices live in a collapsed section; the destination preview stays visible.
        self.output = OutputDirWidget(ctx)
        self.name_label = QLabel()
        self.name_edit = QLineEdit()
        name_row = QHBoxLayout()
        name_row.addWidget(self.name_label); name_row.addWidget(self.name_edit, 1)
        self.preview_label = QLabel()
        self.preview_label.setObjectName("Muted")
        self.preview_label.setWordWrap(True)
        self.g_out = CollapsibleSection()
        self.g_out.add(self.output); self.g_out.add_layout(name_row)

        self.b_preview = self.button("process.preview")
        self.start = self.button("process.start", primary=True)
        end = QHBoxLayout(); end.addWidget(self.preview_label, 1); end.addWidget(self.b_preview); end.addWidget(self.start)

        self.content.addLayout(self.header("process.title", "process.subtitle"))
        top = QHBoxLayout()
        top.setSpacing(16)
        left = QVBoxLayout(); left.addWidget(self.drop, 1); left.addLayout(buttons)
        top.addLayout(left, 3); top.addWidget(self.g_info, 2)
        self.drop.setMinimumHeight(190)
        self.content.addLayout(top)
        self.content.addWidget(self.g_ops)
        self.content.addWidget(self.g_out)
        self.content.addLayout(end)
        self.content.addStretch(1)

        self.bind(self.drop.hint.setText, "process.drop_hint")
        self.bind(self.g_info.set_title, "process.file_info")
        self.bind(self.g_ops.set_title, "process.operations")
        self.bind(self.g_out.set_title, "adv.title")
        self.bind(self.note.setText, "process.auto_convert_note")
        self.bind(self.profile_label.setText, "process.load_profile")
        self.bind(self.name_label.setText, "process.out_name")

        self.b_add.clicked.connect(self._pick_files)
        self.b_folder.clicked.connect(self._pick_folder)
        self.b_remove.clicked.connect(self._remove_selected)
        self.b_clear.clicked.connect(self._clear)
        self.files.currentItemChanged.connect(lambda *_: self._on_selection())
        self.ops.changed.connect(self._update_preview)
        self.output.changed.connect(self._update_preview)
        self.name_edit.textChanged.connect(lambda _t: self._update_preview())
        self.profile_combo.activated.connect(self._profile_chosen)
        self.b_preview.clicked.connect(self._preview)
        self.start.clicked.connect(self._start)
        self._fill_profiles()
        self._on_selection()

    def set_pipeline(self, ops: list[str]) -> None:
        """Preload the pipeline (quick actions); same call as choosing the operations by hand."""
        self.ops.set_ops([o for o in ops if o in PROCESS_OPS])

    # ----------------------------------------------------------------- i18n
    def retranslate(self) -> None:
        super().retranslate()
        self.output.retranslate()
        self.ops.retranslate()
        self._fill_profiles()
        self._on_selection()

    def on_show(self) -> None:
        self._fill_profiles()

    def _fill_profiles(self) -> None:
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        self.profile_combo.addItem(tr("process.choose_profile"), None)
        for p in self.ctx.profiles.list():
            self.profile_combo.addItem(p.name, p.id)
        self.profile_combo.blockSignals(False)

    def _profile_chosen(self, index: int) -> None:
        pid = self.profile_combo.itemData(index)
        profile = self.ctx.profiles.get(pid) if pid else None
        if profile is None:
            return
        self.ops.set_ops([o for o in profile.ops if o in PROCESS_OPS])  # "extract" does not apply here
        self.output.set_value(profile.output_dir)

    # ---------------------------------------------------------------- files
    def _paths(self) -> list[Path]:
        return [Path(self.files.item(i).data(Qt.ItemDataRole.UserRole)) for i in range(self.files.count())]

    def _pick_files(self) -> None:
        self.add_paths(pick_files(self, "process.pick_title", "process.pick_filter"))

    def _pick_folder(self) -> None:
        folder = pick_folder(self)
        if folder:
            self.add_paths([folder])

    def add_paths(self, paths: list[Path]) -> None:
        s = self.ctx.settings
        found = scan_inputs(paths, s.recursive_scan, s.legacy_sort_order)
        subs = [p for p in found.files if classify_path(p) is InputKind.SUBTITLE]
        if not subs:
            info(self, "process.no_subs_title", tr("process.no_subs_text"))
            return
        known = set(self._paths())
        for path in subs:
            if path in known:
                continue
            item = QListWidgetItem(path.name)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(str(path))
            self.files.addItem(item)
        if self.files.currentRow() < 0 and self.files.count():
            self.files.setCurrentRow(0)
        self._on_selection()

    def _remove_selected(self) -> None:
        row = self.files.currentRow()
        if row >= 0:
            self.files.takeItem(row)
        self._on_selection()

    def _clear(self) -> None:
        self.files.clear()
        self._on_selection()

    def _current(self) -> Path | None:
        item = self.files.currentItem()
        return Path(item.data(Qt.ItemDataRole.UserRole)) if item is not None else None

    def _on_selection(self) -> None:
        path = self._current()
        n = self.files.count()
        self.b_remove.setEnabled(n > 0)
        self.b_clear.setEnabled(n > 0)
        self.start.setEnabled(n > 0)
        self.b_preview.setEnabled(path is not None)
        single = n == 1
        self.name_edit.setEnabled(single)  # a custom name only makes sense for one output
        self.name_label.setEnabled(single)
        if path is None:
            self.file_info.setText(tr("process.no_file"))
            self.name_edit.blockSignals(True); self.name_edit.setText(""); self.name_edit.blockSignals(False)
            self.preview_label.setText("")
            return
        ext = path.suffix.lower()
        fmt = tr("process.fmt_ass") if ext == ".ass" else tr("process.fmt_convert", ext=ext)
        try:
            size = human_size(path.stat().st_size)
        except OSError:
            size = "?"
        self.file_info.setText(tr("process.info", name=path.name, folder=str(path.parent), size=size, fmt=fmt))
        if single:
            self.name_edit.blockSignals(True)
            self.name_edit.setText(self._default_name(path))
            self.name_edit.blockSignals(False)
        self._update_preview()

    def _default_name(self, path: Path) -> str:
        ops = self.ops.ops()
        ext = ".ass" if ops else path.suffix.lower()
        return finalize_name(path.stem, ext)

    def _update_preview(self) -> None:
        self.g_out.set_summary(tr("adv.summary_output", where=self.output.kind.currentText()))
        path = self._current()
        if path is None:
            return
        ops = self.ops.ops()
        name = self.name_edit.text().strip() if self.files.count() == 1 and self.name_edit.text().strip() else self._default_name(path)
        if self.files.count() == 1:  # keep the suggested name in step with the pipeline's result extension
            name = finalize_name(name, ".ass" if ops else path.suffix.lower())
        folder = resolve_output_dir(self.output.value(), path, self.ctx.settings.effective_output_dir())
        self.preview_label.setText(
            tr("process.preview_dest", path=str(preview_destination(folder, name)), ops=pipeline_text(ops))
        )

    # -------------------------------------------------------------- actions
    def _all_paths(self) -> list[Path]:
        return self._paths()

    def _plan(self) -> BatchPlan:
        custom = self.name_edit.text().strip() if self.files.count() == 1 else ""
        items = [BatchItem(p, output_name=custom or None) for p in self._all_paths()]
        return BatchPlan(ConfigMode.GLOBAL, self.ops.ops(), output_dir=self.output.value(), items=items)

    def _preview(self) -> None:
        path = self._current()
        ops = [o for o in self.ops.ops() if o in PROCESSING_OPS]
        if path is None:
            return
        if not ops:
            warn(self, "process.none_title", tr("process.no_ops_text"))
            return
        spec_stub = BatchItem(path)
        res = resolve_ops_for_input(InputKind.SUBTITLE, ops, path.suffix)
        from ..core.models import JobSpec

        if not ensure_tools(self, self.ctx, [JobSpec(path, res.ops or ops, Path("."))]):
            return
        self.b_preview.setEnabled(False)

        def done(rows) -> None:
            self.b_preview.setEnabled(True)
            PreviewDialog(self, path.name, rows).exec()

        def failed(exc: BaseException) -> None:
            self.b_preview.setEnabled(True)
            msg = getattr(exc, "msg", None)
            warn(self, "common.error", msg.text() if msg is not None else str(exc))

        del spec_stub
        run_task(lambda: preview_pipeline(self.ctx.toolbox, path, ops, self.ctx.settings.effective_temp_dir()), done, failed)

    def _start(self) -> None:
        if not self._all_paths():
            warn(self, "process.none_title", tr("process.none_text"))
            return
        if not self.ops.ops():
            warn(self, "process.none_title", tr("process.no_ops_text"))
            return
        built = build_jobs(self._plan(), self.ctx.probe, self.ctx.settings.effective_output_dir())
        if submit_built(self, self.ctx, built):
            self.navigate.emit("queue")
