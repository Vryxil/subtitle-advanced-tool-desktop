"""Settings: language, theme, folders, processing options, dependencies, log."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
    QFileDialog,
)

from .. import __version__
from ..core.settings import LOG_LEVELS
from ..localization.translations import tr
from ..utils.dependencies import check_dependencies
from ..utils.logging import log_file_path
from .common import Page, open_folder
from .components.card import Card
from .dialogs.log_dialog import LogDialog


class SettingsPage(Page):
    MAX_WIDTH = 880  # a form reads better in a narrower column

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._loading = True
        s = ctx.settings

        self.language = QComboBox()
        self.theme = QComboBox()
        self.g_ui = Card()
        self.l_lang, self.l_theme = QLabel(), QLabel()
        for lab, w in ((self.l_lang, self.language), (self.l_theme, self.theme)):
            r = QHBoxLayout(); r.addWidget(lab); r.addWidget(w, 1); self.g_ui.add_layout(r)

        self.output_dir, self.temp_dir = QLineEdit(), QLineEdit()
        self.b_out, self.b_tmp = QPushButton(), QPushButton()
        self.l_out, self.l_tmp = QLabel(), QLabel()
        self.g_dirs = Card()
        for lab, edit, btn in ((self.l_out, self.output_dir, self.b_out), (self.l_tmp, self.temp_dir, self.b_tmp)):
            r = QHBoxLayout(); r.addWidget(lab); r.addWidget(edit, 1); r.addWidget(btn); self.g_dirs.add_layout(r)
        self.never = QLabel()
        self.never.setObjectName("Muted")
        self.never.setWordWrap(True)
        self.g_dirs.add(self.never)

        self.recursive, self.legacy_sort = QCheckBox(), QCheckBox()
        self.keep_temp, self.notifications, self.confirm_exit = QCheckBox(), QCheckBox(), QCheckBox()
        self.parallel = QSpinBox()
        self.parallel.setRange(1, 4)
        self.l_par = QLabel()
        self.restart_note = QLabel()
        self.restart_note.setObjectName("Muted")
        self.g_proc = Card()
        for w in (self.recursive, self.legacy_sort, self.keep_temp, self.notifications, self.confirm_exit):
            self.g_proc.add(w)
        r = QHBoxLayout(); r.addWidget(self.l_par); r.addWidget(self.parallel); r.addStretch(1); self.g_proc.add_layout(r)
        self.g_proc.add(self.restart_note)

        self.log_level = QComboBox()
        self.log_level.addItems(LOG_LEVELS)
        self.l_level = QLabel()
        self.b_view_log, self.b_log_folder = QPushButton(), QPushButton()
        self.g_log = Card()
        ll = QHBoxLayout()
        ll.addWidget(self.l_level); ll.addWidget(self.log_level); ll.addStretch(1)
        ll.addWidget(self.b_view_log); ll.addWidget(self.b_log_folder)
        self.g_log.add_layout(ll)

        self.deps = QTableWidget(0, 5)
        self.deps.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.deps.verticalHeader().setVisible(False)
        self.deps.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.b_recheck = QPushButton()
        self.deps.setMinimumHeight(190)
        self.g_deps = Card()
        self.g_deps.add(self.deps)
        r = QHBoxLayout(); r.addStretch(1); r.addWidget(self.b_recheck); self.g_deps.add_layout(r)

        self.about = QLabel()
        self.about.setObjectName("Muted")
        self.about.setWordWrap(True)
        self.g_about = Card()
        self.g_about.add(self.about)

        self.cat_labels = []
        self.content.addLayout(self.header("settings.title", "settings.subtitle"))
        for tkey, groups in (("settings.cat_general", (self.g_ui,)),
                             ("settings.cat_files", (self.g_dirs, self.g_proc)),
                             ("settings.cat_system", (self.g_deps, self.g_log, self.g_about))):
            lab = QLabel()
            lab.setObjectName("H2")
            self.bind(lab.setText, tkey)
            self.cat_labels.append(lab)
            self.content.addWidget(lab)
            for g in groups:
                self.content.addWidget(g)
        self.content.addStretch(1)

        self._texts()
        self._load(s)
        self._loading = False

        self.language.currentIndexChanged.connect(lambda *_: self._save("language", self.language.currentData()))
        self.theme.currentIndexChanged.connect(lambda *_: self._save("theme", self.theme.currentData()))
        self.output_dir.editingFinished.connect(lambda: self._save("output_dir", self.output_dir.text().strip()))
        self.temp_dir.editingFinished.connect(lambda: self._save("temp_dir", self.temp_dir.text().strip()))
        self.b_out.clicked.connect(lambda: self._browse(self.output_dir, "output_dir"))
        self.b_tmp.clicked.connect(lambda: self._browse(self.temp_dir, "temp_dir"))
        for box, key in ((self.recursive, "recursive_scan"), (self.legacy_sort, "legacy_sort_order"),
                         (self.keep_temp, "keep_temp_on_failure"), (self.notifications, "notifications"),
                         (self.confirm_exit, "confirm_exit_while_busy")):
            box.toggled.connect(lambda v, k=key: self._save(k, bool(v)))
        self.parallel.valueChanged.connect(lambda v: self._save("parallel_jobs", int(v)))
        self.log_level.currentTextChanged.connect(lambda t: self._save("log_level", t))
        self.b_view_log.clicked.connect(lambda: LogDialog(self).exec())
        self.b_log_folder.clicked.connect(lambda: open_folder(log_file_path().parent))
        self.b_recheck.clicked.connect(self.refresh_deps)

    # ------------------------------------------------------------------ text
    def _texts(self) -> None:
        for lab, key in ((self.l_lang, "settings.language"), (self.l_theme, "settings.theme"),
                         (self.l_out, "settings.output_dir"), (self.l_tmp, "settings.temp_dir"),
                         (self.l_par, "settings.parallel"), (self.l_level, "settings.log_level")):
            self.bind(lab.setText, key)
        for box, key in ((self.recursive, "settings.recursive"), (self.legacy_sort, "settings.legacy_sort"),
                         (self.keep_temp, "settings.keep_temp"), (self.notifications, "settings.notifications"),
                         (self.confirm_exit, "settings.confirm_exit")):
            self.bind(box.setText, key)
        for grp, key in ((self.g_ui, "settings.g_interface"), (self.g_dirs, "settings.g_folders"),
                         (self.g_proc, "settings.g_processing"), (self.g_log, "settings.g_logging"),
                         (self.g_deps, "settings.g_deps"), (self.g_about, "settings.g_about")):
            self.bind(grp.set_title, key)
        for btn, key in ((self.b_out, "common.browse"), (self.b_tmp, "common.browse"),
                         (self.b_view_log, "settings.view_log"), (self.b_log_folder, "settings.open_log_folder"),
                         (self.b_recheck, "settings.recheck")):
            self.bind(btn.setText, key)
        self.bind(self.never.setText, "settings.never_overwrite")
        self.bind(self.restart_note.setText, "settings.restart_note")
        self.bind(self.about.setText, "settings.about", version=__version__)
        self._combos()
        self.output_dir.setPlaceholderText(str(self.ctx.settings.effective_output_dir()))
        self.temp_dir.setPlaceholderText(tr("settings.tmp_default"))
        self.deps.setHorizontalHeaderLabels(
            [tr("settings.dep_name"), tr("settings.dep_status"), tr("settings.dep_purpose"), tr("settings.dep_path"), ""]
        )

    def _combos(self) -> None:
        for combo, items, current in (
            (self.language, [("auto", "settings.lang_auto"), ("es", "settings.lang_es"), ("en", "settings.lang_en")],
             self.ctx.settings.language),
            (self.theme, [("dark", "settings.theme_dark"), ("light", "settings.theme_light")], self.ctx.settings.theme),
        ):
            combo.blockSignals(True)
            combo.clear()
            for value, key in items:
                combo.addItem(tr(key), value)
            combo.setCurrentIndex(max(0, combo.findData(current)))
            combo.blockSignals(False)

    def _load(self, s) -> None:
        self.output_dir.setText(s.output_dir)
        self.temp_dir.setText(s.temp_dir)
        self.recursive.setChecked(s.recursive_scan)
        self.legacy_sort.setChecked(s.legacy_sort_order)
        self.keep_temp.setChecked(s.keep_temp_on_failure)
        self.notifications.setChecked(s.notifications)
        self.confirm_exit.setChecked(s.confirm_exit_while_busy)
        self.parallel.setValue(s.parallel_jobs)
        self.log_level.setCurrentText(s.log_level)
        self.refresh_deps()

    def retranslate(self) -> None:
        super().retranslate()
        self._loading = True
        self._combos()
        self.deps.setHorizontalHeaderLabels(
            [tr("settings.dep_name"), tr("settings.dep_status"), tr("settings.dep_purpose"), tr("settings.dep_path"), ""]
        )
        self.temp_dir.setPlaceholderText(tr("settings.tmp_default"))
        self._loading = False
        self.refresh_deps()

    def on_show(self) -> None:
        self.refresh_deps()

    # ----------------------------------------------------------------- logic
    def _browse(self, edit: QLineEdit, key: str) -> None:
        chosen = QFileDialog.getExistingDirectory(self, tr("common.pick_folder"), edit.text())
        if chosen:
            edit.setText(chosen)
            self._save(key, chosen)

    def _save(self, key: str, value) -> None:
        if self._loading:
            return
        self.ctx.settings_store.update(**{key: value})  # validated + persisted atomically

    def refresh_deps(self) -> None:
        deps = check_dependencies(with_versions=True, toolbox=self.ctx.toolbox)
        self.deps.setRowCount(0)
        for d in deps:
            row = self.deps.rowCount()
            self.deps.insertRow(row)
            status = tr("settings.dep_ok") if d.ok else tr("settings.dep_missing", package=d.arch_package)
            location = (d.path + (f"  ({d.version})" if d.version else "")) if d.ok else ""
            for col, text in enumerate((d.name, status, tr(d.purpose_key), location, "")):
                self.deps.setItem(row, col, QTableWidgetItem(text))
