from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class StatTile(QFrame):
    """Big number + caption."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("StatTile")
        self.value = QLabel("0")
        self.value.setObjectName("StatValue")
        self.caption = QLabel()
        self.caption.setObjectName("Muted")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(2)
        lay.addWidget(self.value)
        lay.addWidget(self.caption)

    def set(self, value: int | str, caption: str) -> None:
        self.value.setText(str(value))
        self.caption.setText(caption)
