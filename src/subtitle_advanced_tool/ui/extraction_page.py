"""Extract subtitles: MKV files -> track table -> queued extraction jobs."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QTableWidget,
    QTableWidgetItem,
)

from ..core.batch_manager import BatchItem, BatchPlan, ConfigMode, build_jobs, scan_inputs, suggest_track_names
from ..core.episode_detection import detect_episode
from ..core.extraction import SubtitleTrack
from ..core.file_manager import preview_destination
from ..core.operations import OP_EXTRACT, OP_CONVERT, PROCESSING_OPS, classify_path, InputKind
from ..core.batch_manager import resolve_output_dir
from ..localization.translations import tr
from ..workers.tasks import run_task
from .components.card import Card
from .components.collapsible import CollapsibleSection
from .common import (
    DropArea,
    OpSequenceEditor,
    OutputDirWidget,
    Page,
    info,
    pick_files,
    pick_folder,
    submit_built,
    warn,
)

COL_USE, COL_ID, COL_LANG, COL_CODEC, COL_NAME, COL_TYPE, COL_OUT = range(7)


@dataclass
class FileState:
    tracks: list[SubtitleTrack] | None = None  # None while analyzing
    error: str = ""
    checked: set[int] = field(default_factory=set)
    names: dict[int, str] = field(default_factory=dict)  # names typed by the user
    episode: str = ""  # editable; "" = file name is used


class ExtractionPage(Page):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.states: dict[Path, FileState] = {}
        self._filling = False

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

        self.table = QTableWidget(0, 7)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(COL_OUT, QHeaderView.ResizeMode.Stretch)
        self.table_state = QLabel()
        self.table_state.setObjectName("Muted")
        self.b_all = self.button("extract.select_all")
        self.b_none = self.button("extract.select_none")
        sel_row = QHBoxLayout()
        sel_row.addWidget(self.table_state, 1); sel_row.addWidget(self.b_all); sel_row.addWidget(self.b_none)
        self.table.setMinimumHeight(200)
        self.g_tracks = Card()
        self.g_tracks.add_layout(sel_row); self.g_tracks.add(self.table, 1)

        self.episode_label = QLabel()
        self.episode_edit = QLineEdit()
        self.episode_info = QLabel()
        self.episode_info.setObjectName("Muted")
        ep_row = QHBoxLayout()
        ep_row.addWidget(self.episode_label); ep_row.addWidget(self.episode_edit); ep_row.addWidget(self.episode_info, 1)
        self.output = OutputDirWidget(ctx)
        self.dest_preview = QLabel()
        self.dest_preview.setObjectName("Muted")
        self.dest_preview.setWordWrap(True)
        self.after = QCheckBox()
        self.post_ops = OpSequenceEditor((OP_CONVERT,) + PROCESSING_OPS)
        self.post_ops.setVisible(False)
        self.g_opts = CollapsibleSection()  # advanced: episode, destination, chained processing
        self.g_opts.add_layout(ep_row); self.g_opts.add(self.output)
        self.g_opts.add(self.after); self.g_opts.add(self.post_ops)

        self.start = self.button("extract.start", primary=True)
        self.drop.setMinimumHeight(170)
        self.content.addLayout(self.header("extract.title", "extract.subtitle"))
        self.content.addWidget(self.drop)
        self.content.addLayout(buttons)
        self.content.addWidget(self.g_tracks)
        self.content.addWidget(self.g_opts)
        end = QHBoxLayout(); end.addWidget(self.dest_preview, 1); end.addWidget(self.start)
        self.content.addLayout(end)
        self.content.addStretch(1)

        self.bind(self.drop.hint.setText, "extract.drop_hint")
        self.bind(self.g_tracks.set_title, "extract.tracks")
        self.bind(self.g_opts.set_title, "adv.title")
        self.bind(self.episode_label.setText, "extract.episode")
        self.bind(self.after.setText, "extract.process_after")
        self._set_headers()

        self.b_add.clicked.connect(self._pick_files)
        self.b_folder.clicked.connect(self._pick_folder)
        self.b_remove.clicked.connect(self._remove_selected)
        self.b_clear.clicked.connect(self._clear)
        self.b_all.clicked.connect(lambda: self._check_all(True))
        self.b_none.clicked.connect(lambda: self._check_all(False))
        self.files.currentItemChanged.connect(lambda *_: self._show_current())
        self.table.itemChanged.connect(self._table_edited)
        self.episode_edit.textEdited.connect(self._episode_edited)
        self.after.toggled.connect(self.post_ops.setVisible)
        self.output.changed.connect(self._update_preview)
        self.start.clicked.connect(self._start)
        self._update_buttons()

    # ----------------------------------------------------------------- i18n
    def _set_headers(self) -> None:
        keys = ["extract.col_use", "extract.col_id", "extract.col_lang", "extract.col_codec",
                "extract.col_name", "extract.col_type", "extract.col_output"]
        self.table.setHorizontalHeaderLabels([tr(k) for k in keys])

    def retranslate(self) -> None:
        super().retranslate()
        self._set_headers()
        self.output.retranslate()
        self.post_ops.retranslate()
        self._show_current()

    # ---------------------------------------------------------------- files
    def _pick_files(self) -> None:
        self.add_paths(pick_files(self, "extract.pick_title", "extract.pick_filter"))

    def _pick_folder(self) -> None:
        folder = pick_folder(self)
        if folder:
            self.add_paths([folder])

    def add_paths(self, paths: list[Path]) -> None:
        s = self.ctx.settings
        found = scan_inputs(paths, s.recursive_scan, s.legacy_sort_order)
        mkvs = [p for p in found.files if classify_path(p) is InputKind.MKV]
        if not mkvs:
            info(self, "extract.no_mkv_title", tr("extract.no_mkv_text"))
            return
        for path in mkvs:
            if path in self.states:
                continue
            self.states[path] = FileState()
            item = QListWidgetItem(path.name)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(str(path))
            self.files.addItem(item)
            self._analyze(path)
        if self.files.currentRow() < 0 and self.files.count():
            self.files.setCurrentRow(0)
        self._update_buttons()

    def _analyze(self, path: Path) -> None:
        def done(tracks: list[SubtitleTrack]) -> None:
            st = self.states.get(path)
            if st is None:
                return  # removed meanwhile
            st.tracks = tracks
            st.checked = {tracks[0].id} if tracks else set()
            self._refresh_if_current(path)

        def failed(exc: BaseException) -> None:
            st = self.states.get(path)
            if st is None:
                return
            st.tracks = []
            msg = getattr(exc, "msg", None)
            st.error = msg.text() if msg is not None else str(exc)
            self._refresh_if_current(path)

        run_task(lambda: self.ctx.probe(path), done, failed)

    def _current_path(self) -> Path | None:
        item = self.files.currentItem()
        return Path(item.data(Qt.ItemDataRole.UserRole)) if item is not None else None

    def _refresh_if_current(self, path: Path) -> None:
        if self._current_path() == path:
            self._show_current()
        self._update_buttons()

    def _remove_selected(self) -> None:
        path = self._current_path()
        if path is not None:
            self.states.pop(path, None)
            self.files.takeItem(self.files.currentRow())
            self._show_current()
        self._update_buttons()

    def _clear(self) -> None:
        self.states.clear()
        self.files.clear()
        self._show_current()
        self._update_buttons()

    def _update_buttons(self) -> None:
        has = self.files.count() > 0
        self.b_remove.setEnabled(has)
        self.b_clear.setEnabled(has)
        self.start.setEnabled(any(s.tracks for s in self.states.values()))

    # --------------------------------------------------------------- tracks
    def _display_names(self, path: Path, st: FileState) -> dict[int, str]:
        assert st.tracks is not None
        episode = st.episode or None
        chosen = [t for t in st.tracks if t.id in st.checked]
        suggested = suggest_track_names(path, chosen, episode)
        for t in st.tracks:
            if t.id not in suggested:
                suggested[t.id] = suggest_track_names(path, [t], episode)[t.id]
        suggested.update({i: n for i, n in st.names.items() if n})
        return suggested

    def _show_current(self) -> None:
        path = self._current_path()
        self._filling = True
        try:
            self.table.setRowCount(0)
            st = self.states.get(path) if path else None
            self.episode_edit.setEnabled(st is not None and bool(st.tracks))
            if path is None or st is None:
                self.table_state.setText(tr("extract.no_file"))
                self.episode_edit.setText("")
                self.episode_info.setText("")
                self.dest_preview.setText("")
                return
            if st.tracks is None:
                self.table_state.setText(tr("extract.analyzing"))
                return
            if st.error:
                self.table_state.setText(tr("extract.probe_error", error=st.error))
                return
            detected = detect_episode(path.name)
            if not st.episode and detected:
                st.episode = detected
            self.episode_edit.setText(st.episode)
            self.episode_info.setText(
                tr("extract.detected", episode=detected) if detected else tr("extract.not_detected")
            )
            self.table_state.setText(tr("extract.n_tracks", n=len(st.tracks)))
            names = self._display_names(path, st)
            for t in st.tracks:
                row = self.table.rowCount()
                self.table.insertRow(row)
                use = QTableWidgetItem()
                use.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
                use.setCheckState(Qt.CheckState.Checked if t.id in st.checked else Qt.CheckState.Unchecked)
                use.setData(Qt.ItemDataRole.UserRole, t.id)
                self.table.setItem(row, COL_USE, use)
                for col, text in ((COL_ID, str(t.id)), (COL_LANG, t.language), (COL_CODEC, t.codec_id),
                                  (COL_NAME, t.name), (COL_TYPE, t.type)):
                    cell = QTableWidgetItem(text)
                    cell.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                    self.table.setItem(row, col, cell)
                out = QTableWidgetItem(names[t.id])
                out.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, COL_OUT, out)
        finally:
            self._filling = False
        self._update_preview()

    def _table_edited(self, item: QTableWidgetItem) -> None:
        if self._filling:
            return
        path = self._current_path()
        st = self.states.get(path) if path else None
        if st is None or not st.tracks:
            return
        track_id = int(self.table.item(item.row(), COL_USE).data(Qt.ItemDataRole.UserRole))
        if item.column() == COL_USE:
            if item.checkState() == Qt.CheckState.Checked:
                st.checked.add(track_id)
            else:
                st.checked.discard(track_id)
            QTimer.singleShot(0, self._show_current)  # names depend on how many tracks are ticked; rebuild after the signal
        elif item.column() == COL_OUT:
            text = item.text().strip()
            if text:
                st.names[track_id] = text
            else:
                st.names.pop(track_id, None)
            self._update_preview()
        self._update_buttons()

    def _check_all(self, on: bool) -> None:
        path = self._current_path()
        st = self.states.get(path) if path else None
        if st is None or not st.tracks:
            return
        st.checked = {t.id for t in st.tracks} if on else set()
        self._show_current()

    def _episode_edited(self, text: str) -> None:
        path = self._current_path()
        st = self.states.get(path) if path else None
        if st is not None:
            st.episode = text.strip()
            st.names.clear()  # episode changed: suggestions are recomputed
            self._show_current()

    def _update_preview(self) -> None:
        self.g_opts.set_summary(tr("adv.summary_output", where=self.output.kind.currentText()))
        path = self._current_path()
        st = self.states.get(path) if path else None
        if st is None or not st.tracks or not st.checked:
            self.dest_preview.setText("")
            return
        names = self._display_names(path, st)
        first = next(t for t in st.tracks if t.id in st.checked)
        folder = resolve_output_dir(self.output.value(), path, self.ctx.settings.effective_output_dir())
        self.dest_preview.setText(tr("extract.preview", path=preview_destination(folder, names[first.id])))

    # ---------------------------------------------------------------- start
    def _start(self) -> None:
        items: list[BatchItem] = []
        for path, st in self.states.items():
            if st.tracks and st.checked:
                items.append(BatchItem(path, track_ids=sorted(st.checked), track_names=dict(st.names),
                                       episode=st.episode or None))
        if not items:
            warn(self, "extract.none_title", tr("extract.none_text"))
            return
        ops = [OP_EXTRACT] + (self.post_ops.ops() if self.after.isChecked() else [])
        plan = BatchPlan(ConfigMode.GLOBAL, ops, output_dir=self.output.value(), items=items)
        cache = {p: s.tracks for p, s in self.states.items()}  # already probed: no GUI-thread subprocess
        built = build_jobs(plan, lambda p: cache[p] or [], self.ctx.settings.effective_output_dir())
        if submit_built(self, self.ctx, built):
            self.navigate.emit("queue")
