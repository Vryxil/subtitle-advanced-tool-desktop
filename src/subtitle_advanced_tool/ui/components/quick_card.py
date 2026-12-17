from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from ..icons import ACCENT, icon


class QuickCard(QPushButton):
    """Clickable card (a real button, so it is keyboard-focusable)."""

    def __init__(self, icon_name: str) -> None:
        super().__init__()
        self.setObjectName("QuickCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(104)
        glyph = QLabel()
        glyph.setObjectName("IconBubble")
        glyph.setPixmap(icon(icon_name, ACCENT, 22).pixmap(22, 22))
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label = QLabel()
        self.title_label.setObjectName("CardTitle")
        self.desc_label = QLabel()
        self.desc_label.setObjectName("Muted")
        self.desc_label.setWordWrap(True)
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(self.title_label)
        col.addWidget(self.desc_label)
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 14, 16, 14)
        row.setSpacing(14)
        row.addWidget(glyph, 0, Qt.AlignmentFlag.AlignTop)
        row.addLayout(col, 1)
        for w in (glyph, self.title_label, self.desc_label):  # let clicks reach the button
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_texts(self, title: str, text: str) -> None:
        self.title_label.setText(title)
        self.desc_label.setText(text)
