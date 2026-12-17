"""Drag & drop surfaces (pure presentation: they only emit what was dropped)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..icons import ACCENT, icon


class DropFrame(QFrame):
    """Frame that accepts dropped files/folders and emits their paths."""

    paths_dropped = Signal(object)  # list[Path]

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)

    def _set_dragging(self, on: bool) -> None:
        self.setProperty("dragging", "true" if on else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def dragEnterEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_dragging(True)

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        self._set_dragging(False)

    def dropEvent(self, event) -> None:  # noqa: N802
        self._set_dragging(False)
        paths = [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()]
        if paths:
            event.acceptProposedAction()
            self.paths_dropped.emit(paths)


class DropArea(DropFrame):
    """Compact drop target wrapping a file list (used inside tool pages)."""

    def __init__(self, inner: QWidget | None = None) -> None:
        super().__init__()
        self.setObjectName("DropArea")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        self.hint = QLabel()
        self.hint.setObjectName("Muted")
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.hint)
        if inner is not None:
            lay.addWidget(inner)


class DropZone(DropFrame):
    """Large hero drop target for the home page."""

    browse_files = Signal()
    browse_folder = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("DropZone")
        self.setMinimumHeight(190)
        self.glyph = QLabel()
        self.glyph.setObjectName("IconBubble")
        self.glyph.setPixmap(icon("upload", ACCENT, 30).pixmap(30, 30))
        self.glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title = QLabel()
        self.title.setObjectName("DropTitle")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle = QLabel()
        self.subtitle.setObjectName("Muted")
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle.setWordWrap(True)
        self.b_files, self.b_folder = QPushButton(), QPushButton()
        self.b_files.setObjectName("Primary")
        self.b_files.clicked.connect(lambda: self.browse_files.emit())
        self.b_folder.clicked.connect(lambda: self.browse_folder.emit())
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.b_files)
        buttons.addWidget(self.b_folder)
        buttons.addStretch(1)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(8)
        lay.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self.glyph)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(self.title)
        lay.addWidget(self.subtitle)
        lay.addSpacing(6)
        lay.addLayout(buttons)
        lay.addStretch(1)

    def set_texts(self, title: str, subtitle: str, files: str, folder: str) -> None:
        self.title.setText(title)
        self.subtitle.setText(subtitle)
        self.b_files.setText(files)
        self.b_folder.setText(folder)
