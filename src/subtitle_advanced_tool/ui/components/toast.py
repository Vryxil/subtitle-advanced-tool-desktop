"""Non-blocking notifications (bottom-right) with a short fade."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QObject, QPropertyAnimation, Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..icons import NEUTRAL, icon

KIND_ICONS = {"success": ("check-circle", "#34d399"), "error": ("alert", "#f87171"),
              "info": ("info", "#60a5fa"), "warning": ("alert", "#fbbf24")}
MAX_VISIBLE = 4


class Toast(QFrame):
    def __init__(self, kind: str, title: str, text: str, on_close) -> None:
        super().__init__()
        self.kind = kind
        self.setObjectName("Toast")
        self.setProperty("kind", kind)
        self.setFixedWidth(340)
        name, color = KIND_ICONS.get(kind, KIND_ICONS["info"])
        glyph = QLabel()
        glyph.setPixmap(icon(name, color, 20).pixmap(20, 20))
        glyph.setAlignment(Qt.AlignmentFlag.AlignTop)
        t = QLabel(title)
        t.setObjectName("ToastTitle")
        t.setWordWrap(True)
        body = QLabel(text)
        body.setObjectName("Muted")
        body.setWordWrap(True)
        body.setVisible(bool(text))
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(t)
        col.addWidget(body)
        close = QPushButton()
        close.setObjectName("IconButton")
        close.setIcon(icon("close", NEUTRAL, 14))
        close.clicked.connect(lambda: on_close(self))
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 12, 10, 12)
        row.setSpacing(10)
        row.addWidget(glyph)
        row.addLayout(col, 1)
        row.addWidget(close, 0, Qt.AlignmentFlag.AlignTop)
        self._effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._effect)
        self._anim: QPropertyAnimation | None = None

    def fade(self, start: float, end: float, then=None, ms: int = 180) -> None:
        anim = QPropertyAnimation(self._effect, b"opacity", self)
        anim.setDuration(ms)
        anim.setStartValue(start)
        anim.setEndValue(end)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        if then is not None:
            anim.finished.connect(then)
        self._anim = anim
        anim.start()


class ToastManager(QObject):
    """Stacks toasts over ``window``; ``history`` keeps what was shown (for tests/logs)."""

    def __init__(self, window: QWidget, bottom_inset=lambda: 0) -> None:
        super().__init__(window)
        self.window = window
        self.bottom_inset = bottom_inset
        self.history: list[tuple[str, str, str]] = []
        self.toasts: list[Toast] = []
        self.host = QWidget(window)
        self.host.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.layout = QVBoxLayout(self.host)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(8)
        self.host.setVisible(False)

    def show(self, kind: str, title: str, text: str = "", ms: int = 6000) -> Toast:
        self.history.append((kind, title, text))
        while len(self.toasts) >= MAX_VISIBLE:
            self._remove(self.toasts[0], animate=False)
        toast = Toast(kind, title, text, self.dismiss)
        self.toasts.append(toast)
        self.layout.addWidget(toast)
        self.host.setVisible(True)
        toast.fade(0.0, 1.0)
        if ms > 0 and kind != "error":  # errors stay until dismissed
            QTimer.singleShot(ms, lambda t=toast: self.dismiss(t))
        self.reposition()
        return toast

    def dismiss(self, toast: Toast) -> None:
        if toast in self.toasts:
            toast.fade(1.0, 0.0, then=lambda t=toast: self._remove(t, animate=False), ms=140)

    def _remove(self, toast: Toast, animate: bool = False) -> None:
        if toast not in self.toasts:
            return
        self.toasts.remove(toast)
        self.layout.removeWidget(toast)
        toast.setParent(None)
        toast.deleteLater()
        self.host.setVisible(bool(self.toasts))
        self.reposition()

    def reposition(self) -> None:
        self.host.adjustSize()
        w, h = self.host.width(), self.host.height()
        self.host.move(max(0, self.window.width() - w - 24), max(0, self.window.height() - h - self.bottom_inset() - 16))
        self.host.raise_()
