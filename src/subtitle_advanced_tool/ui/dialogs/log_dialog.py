"""Viewer for the application log."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout

from ...localization.translations import tr
from ...utils.logging import log_file_path, memory_lines
from ..common import open_folder


class LogDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("log.title"))
        self.resize(820, 480)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        path = QLabel(tr("log.file", path=log_file_path()))
        path.setObjectName("Muted")
        path.setWordWrap(True)
        b_refresh, b_copy = QPushButton(tr("log.refresh")), QPushButton(tr("log.copy"))
        b_folder, b_close = QPushButton(tr("log.open_folder")), QPushButton(tr("common.close"))
        b_refresh.clicked.connect(self.refresh)
        b_copy.clicked.connect(lambda: QApplication.clipboard().setText(self.text.toPlainText()))
        b_folder.clicked.connect(lambda: open_folder(log_file_path().parent))
        b_close.clicked.connect(self.accept)
        row = QHBoxLayout()
        for b in (b_refresh, b_copy, b_folder):
            row.addWidget(b)
        row.addStretch(1); row.addWidget(b_close)
        lay = QVBoxLayout(self)
        lay.addWidget(self.text); lay.addWidget(path); lay.addLayout(row)
        self.refresh()

    def refresh(self) -> None:
        self.text.setPlainText("\n".join(memory_lines()))
        bar = self.text.verticalScrollBar()
        bar.setValue(bar.maximum())
