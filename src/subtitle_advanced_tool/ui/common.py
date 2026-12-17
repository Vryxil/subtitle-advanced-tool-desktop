"""Reusable widgets and helpers shared by the pages."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QScrollArea,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core.batch_manager import SAME_AS_SOURCE, SELECTOR_MODES, BuildResult, TrackSelector
from ..localization.translations import Msg, tr
from ..utils.dependencies import check_dependencies, missing_for_specs
from ..utils.validation import parse_language_list
from .components.dropzone import DropArea  # noqa: F401  (re-exported for the pages)
from .components.pipeline_editor import PipelineEditor


# --------------------------------------------------------------------- dialogs
def warn(parent: QWidget | None, title_key: str, text: str) -> None:
    QMessageBox.warning(parent, tr(title_key), text)


def info(parent: QWidget | None, title_key: str, text: str) -> None:
    QMessageBox.information(parent, tr(title_key), text)


def confirm(parent: QWidget | None, title_key: str, text: str) -> bool:
    answer = QMessageBox.question(parent, tr(title_key), text)
    return answer == QMessageBox.StandardButton.Yes


def open_folder(path: Path | str) -> None:
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def op_label(op: str) -> str:
    return tr(f"op.{op}")


def pipeline_text(ops: list[str]) -> str:
    return " → ".join(op_label(o) for o in ops) if ops else "—"


def human_size(n: int) -> str:
    size = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{n} B"


def ensure_tools(parent: QWidget | None, ctx, specs) -> bool:
    """Tell the user which required tool is missing (with its Arch package)."""
    statuses = check_dependencies(with_versions=False, toolbox=ctx.toolbox)
    missing = missing_for_specs(specs, statuses)
    if not missing:
        return True
    lines = "\n".join(tr("deps.missing_line", name=d.name, package=d.arch_package) for d in missing)
    warn(parent, "deps.missing_title", f"{tr('deps.missing_text')}\n\n{lines}")
    return False


def submit_built(parent: QWidget | None, ctx, built: BuildResult) -> int:
    """Queue a build result; report skipped/failed items. Returns jobs queued."""
    if not built.specs and not built.failed:
        warn(parent, "batch.nothing_title", tr("batch.nothing_text"))
        if built.skipped:
            _report_problems(parent, 0, built)
        return 0
    if not ensure_tools(parent, ctx, built.specs):
        return 0
    jobs = ctx.submit(built)
    if built.skipped or built.failed:
        _report_problems(parent, len(jobs), built)
    return len(jobs)


def _report_problems(parent: QWidget | None, queued: int, built: BuildResult) -> None:
    lines: list[str] = []
    for s in built.skipped:
        lines.append(f"{s.path.name}: " + "; ".join(m.text() for m in s.issues))
    for f in built.failed:
        lines.append(f"{f.spec.source.name}: {f.error.text()}")
    shown = lines[:12]
    if len(lines) > len(shown):
        shown.append(tr("batch.more_problems", n=len(lines) - len(shown)))
    problems = len(built.skipped) + len(built.failed)
    warn(parent, "batch.problems_title", tr("batch.problems_text", queued=queued, problems=problems) + "\n\n" + "\n".join(shown))


# ---------------------------------------------------------------------- widgets
class Page(QWidget):
    """Base page: scrollable, centred content column; remembers translatable
    widgets so the language can change live."""

    navigate = Signal(str)  # page key
    MAX_WIDTH = 1240

    def __init__(self, ctx) -> None:
        super().__init__()
        self.setObjectName("Page")
        self.ctx = ctx
        self._tr_items: list[tuple[Callable[[str], None], str, dict]] = []
        # Pages add their widgets to ``self.content``; the scroll area keeps small
        # windows usable and the max width keeps wide screens readable.
        scroll = QScrollArea()
        scroll.setObjectName("PageScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QWidget()
        holder.setObjectName("PageBody")
        body = QWidget()
        body.setObjectName("PageBody")
        body.setMaximumWidth(self.MAX_WIDTH)
        self.content = QVBoxLayout(body)
        self.content.setContentsMargins(0, 0, 0, 0)
        self.content.setSpacing(18)
        row = QHBoxLayout(holder)
        row.setContentsMargins(32, 28, 32, 28)
        row.addStretch(1)  # stretch + max width = centred column that still fills small windows
        row.addWidget(body, 100)
        row.addStretch(1)
        scroll.setWidget(holder)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def bind(self, setter: Callable[[str], None], key: str, **params) -> None:
        """Apply a translation now and again whenever the language changes."""
        self._tr_items.append((setter, key, params))
        setter(tr(key, **params))

    def retranslate(self) -> None:
        for setter, key, params in self._tr_items:
            setter(tr(key, **params))

    def header(self, title_key: str, subtitle_key: str) -> QVBoxLayout:
        box = QVBoxLayout()
        title, sub = QLabel(), QLabel()
        title.setObjectName("Title")
        sub.setObjectName("Subtitle")
        sub.setWordWrap(True)
        self.bind(title.setText, title_key)
        self.bind(sub.setText, subtitle_key)
        box.addWidget(title)
        box.addWidget(sub)
        return box

    def button(self, key: str, primary: bool = False, danger: bool = False) -> QPushButton:
        b = QPushButton()
        if primary:
            b.setObjectName("Primary")
        if danger:
            b.setObjectName("Danger")
        self.bind(b.setText, key)
        return b

    def label(self, key: str, muted: bool = False, **params) -> QLabel:
        lab = QLabel()
        if muted:
            lab.setObjectName("Muted")
        self.bind(lab.setText, key, **params)
        return lab

    def on_show(self) -> None:  # called by the main window when the page is opened
        pass


OpSequenceEditor = PipelineEditor  # same API as the former two-list editor


class TrackSelectorWidget(QWidget):
    """Which tracks to extract: first / all / by language."""

    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.label = QLabel()
        self.mode = QComboBox()
        self.langs = QLineEdit()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.label); row.addWidget(self.mode); row.addWidget(self.langs, 1)
        self.mode.currentIndexChanged.connect(self._mode_changed)
        self.langs.textChanged.connect(lambda _t: self.changed.emit())
        self.retranslate()

    def retranslate(self) -> None:
        current = self.mode.currentIndex()
        self.label.setText(tr("selector.label"))
        self.mode.blockSignals(True)
        self.mode.clear()
        for m in SELECTOR_MODES:
            self.mode.addItem(tr(f"selector.{m}"), m)
        self.mode.setCurrentIndex(max(0, current))
        self.mode.blockSignals(False)
        self.langs.setPlaceholderText(tr("selector.languages_hint"))
        self._mode_changed()

    def _mode_changed(self, *_args) -> None:
        self.langs.setEnabled(self.mode.currentData() == "language")
        self.changed.emit()

    def selector(self) -> TrackSelector:
        mode = self.mode.currentData() or "first"
        langs = parse_language_list(self.langs.text()) if mode == "language" else []
        return TrackSelector(mode, langs)

    def set_selector(self, sel: TrackSelector) -> None:
        self.mode.setCurrentIndex(max(0, SELECTOR_MODES.index(sel.mode)))
        self.langs.setText(", ".join(sel.languages))


class OutputDirWidget(QWidget):
    """Output folder: default / next to the source / custom."""

    changed = Signal()

    def __init__(self, ctx, allow_source: bool = True) -> None:
        super().__init__()
        self.ctx, self.allow_source = ctx, allow_source
        self.label = QLabel()
        self.kind = QComboBox()
        self.path = QLineEdit()
        self.browse = QPushButton()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.label); row.addWidget(self.kind); row.addWidget(self.path, 1); row.addWidget(self.browse)
        self.kind.currentIndexChanged.connect(self._kind_changed)
        self.path.textChanged.connect(lambda _t: self.changed.emit())
        self.browse.clicked.connect(self._browse)
        self.retranslate()

    def retranslate(self) -> None:
        current = max(0, self.kind.currentIndex())
        self.label.setText(tr("output.label"))
        self.browse.setText(tr("common.browse"))
        self.kind.blockSignals(True)
        self.kind.clear()
        self.kind.addItem(tr("output.default"), "default")
        if self.allow_source:
            self.kind.addItem(tr("output.source"), "source")
        self.kind.addItem(tr("output.custom"), "custom")
        self.kind.setCurrentIndex(min(current, self.kind.count() - 1))
        self.kind.blockSignals(False)
        self._kind_changed()

    def _kind_changed(self, *_args) -> None:
        kind = self.kind.currentData()
        self.path.setEnabled(kind == "custom")
        self.browse.setEnabled(kind == "custom")
        if kind == "default":
            self.path.setText(str(self.ctx.settings.effective_output_dir()))
        elif kind == "source":
            self.path.setText(tr("output.source_hint"))
        self.changed.emit()

    def _browse(self) -> None:
        start = self.path.text() if self.kind.currentData() == "custom" else ""
        chosen = QFileDialog.getExistingDirectory(self, tr("output.choose"), start)
        if chosen:
            self.path.setText(chosen)

    def value(self) -> str:
        """"" (default folder), ``@source`` or an absolute custom path."""
        kind = self.kind.currentData()
        if kind == "source":
            return SAME_AS_SOURCE
        if kind == "custom":
            return self.path.text().strip()
        return ""

    def set_value(self, value: str) -> None:
        if value == SAME_AS_SOURCE and self.allow_source:
            idx = self.kind.findData("source")
        elif value:
            idx = self.kind.findData("custom")
        else:
            idx = self.kind.findData("default")
        self.kind.setCurrentIndex(max(0, idx))
        if value and value != SAME_AS_SOURCE:
            self.path.setText(value)
        self._kind_changed()


def pick_files(parent: QWidget, title_key: str, filter_key: str) -> list[Path]:
    files, _flt = QFileDialog.getOpenFileNames(parent, tr(title_key), "", tr(filter_key))
    return [Path(f) for f in files]


def pick_folder(parent: QWidget) -> Path | None:
    chosen = QFileDialog.getExistingDirectory(parent, tr("common.pick_folder"))
    return Path(chosen) if chosen else None
