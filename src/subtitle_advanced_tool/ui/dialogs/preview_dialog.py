"""Dry-run preview: how many subtitle lines each step keeps."""

from __future__ import annotations

from PySide6.QtWidgets import QAbstractItemView, QDialog, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout

from ...core.subtitle_processing import PreviewRow
from ...localization.translations import tr
from ..common import op_label


class PreviewDialog(QDialog):
    def __init__(self, parent, filename: str, rows: list[PreviewRow]) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("preview.title"))
        self.resize(560, 320)
        intro = QLabel(tr("preview.intro", file=filename))
        intro.setWordWrap(True)
        note = QLabel(tr("preview.note"))
        note.setObjectName("Muted")
        self.table = QTableWidget(len(rows), 4)
        self.table.setHorizontalHeaderLabels(
            [tr("preview.col_step"), tr("preview.col_before"), tr("preview.col_after"), tr("preview.col_removed")]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        for i, r in enumerate(rows):
            for col, text in enumerate((f"{i + 1}. {op_label(r.op)}", str(r.before), str(r.after), str(r.before - r.after))):
                self.table.setItem(i, col, QTableWidgetItem(text))
        close = QPushButton(tr("common.close"))
        close.clicked.connect(self.accept)
        end = QHBoxLayout(); end.addStretch(1); end.addWidget(close)
        lay = QVBoxLayout(self)
        lay.addWidget(intro); lay.addWidget(self.table); lay.addWidget(note); lay.addLayout(end)
