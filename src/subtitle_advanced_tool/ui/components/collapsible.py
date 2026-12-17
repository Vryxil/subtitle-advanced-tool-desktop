"""Collapsible section used for "Advanced options" (animated, discreet)."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..icons import NEUTRAL, icon

_UNBOUNDED = 16777215  # QWIDGETSIZE_MAX


class CollapsibleSection(QFrame):
    toggled = Signal(bool)

    def __init__(self, title: str = "", expanded: bool = False) -> None:
        super().__init__()
        self.setObjectName("Collapsible")
        self._expanded = expanded
        self._anim: QPropertyAnimation | None = None
        self.header = QPushButton(title)
        self.header.setObjectName("CollapsibleHeader")
        self.header.clicked.connect(lambda: self.set_expanded(not self._expanded))
        self.summary = QLabel()
        self.summary.setObjectName("CollapsibleSummary")
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.addWidget(self.header, 1)
        head.addWidget(self.summary)
        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(16, 4, 16, 16)
        self.body_layout.setSpacing(12)
        self.body.setVisible(expanded)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addLayout(head)
        outer.addWidget(self.body)
        self._chevron()

    def _chevron(self) -> None:
        self.header.setIcon(icon("chevron-down" if self._expanded else "chevron-right", NEUTRAL, 16))

    def set_title(self, text: str) -> None:
        self.header.setText(text)

    def set_summary(self, text: str) -> None:
        self.summary.setText(text)

    def is_expanded(self) -> bool:
        return self._expanded

    def add(self, widget: QWidget) -> None:
        self.body_layout.addWidget(widget)

    def add_layout(self, layout) -> None:
        self.body_layout.addLayout(layout)

    def set_expanded(self, on: bool, animate: bool = True) -> None:
        if on == self._expanded:
            return
        self._expanded = on
        self._chevron()
        self.toggled.emit(on)
        if not animate or not self.isVisible():
            self.body.setMaximumHeight(_UNBOUNDED)
            self.body.setVisible(on)
            return
        target = self.body.sizeHint().height()
        start, end = (0, target) if on else (self.body.height(), 0)
        if on:
            self.body.setMaximumHeight(0)
            self.body.setVisible(True)
        anim = QPropertyAnimation(self.body, b"maximumHeight", self)
        anim.setDuration(160)
        anim.setStartValue(start)
        anim.setEndValue(end)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        def finished() -> None:
            self.body.setMaximumHeight(_UNBOUNDED)  # content may change size later
            if not self._expanded:
                self.body.setVisible(False)

        anim.finished.connect(finished)
        self._anim = anim  # keep a reference while it runs
        anim.start()
