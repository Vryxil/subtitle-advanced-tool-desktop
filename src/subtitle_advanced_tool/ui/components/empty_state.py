from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..icons import NEUTRAL, icon


class EmptyState(QWidget):
    def __init__(self, icon_name: str = "file") -> None:
        super().__init__()
        self.glyph = QLabel()
        self.glyph.setPixmap(icon(icon_name, NEUTRAL, 32).pixmap(32, 32))
        self.glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title = QLabel()
        self.title.setObjectName("EmptyTitle")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text = QLabel()
        self.text.setObjectName("Muted")
        self.text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text.setWordWrap(True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 24, 0, 24)
        lay.setSpacing(6)
        for w in (self.glyph, self.title, self.text):
            lay.addWidget(w)

    def set_texts(self, title: str, text: str = "") -> None:
        self.title.setText(title)
        self.text.setText(text)
        self.text.setVisible(bool(text))
