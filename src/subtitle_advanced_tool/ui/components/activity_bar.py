"""Bottom bar: what is running, overall progress and a live log (expandable)."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout, QWidget

from ...localization.translations import tr
from ..activity import ActivityState
from ..icons import NEUTRAL, icon


class ActivityBar(QWidget):
    open_queue = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.log_panel = QFrame()
        self.log_panel.setObjectName("ActivityLog")
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(150)
        pl = QVBoxLayout(self.log_panel)
        pl.setContentsMargins(16, 10, 16, 10)
        pl.addWidget(self.log)
        self.log_panel.setVisible(False)

        self.bar = QFrame()
        self.bar.setObjectName("ActivityBar")
        self.dot = QLabel()
        self.dot.setObjectName("StatusDot")
        self.dot.setProperty("state", "idle")
        self.text = QLabel()
        self.text.setObjectName("Subtitle")
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setFixedWidth(180)
        self.counts = QLabel()
        self.counts.setObjectName("Muted")
        self.b_log = QPushButton()
        self.b_log.setObjectName("Ghost")
        self.b_log.setIcon(icon("terminal", NEUTRAL, 16))
        self.b_log.clicked.connect(self.toggle_log)
        self.b_queue = QPushButton()
        self.b_queue.setObjectName("Ghost")
        self.b_queue.clicked.connect(lambda: self.open_queue.emit())
        row = QHBoxLayout(self.bar)
        row.setContentsMargins(16, 8, 16, 8)
        row.setSpacing(12)
        row.addWidget(self.dot)
        row.addWidget(self.text, 1)
        row.addWidget(self.progress)
        row.addWidget(self.counts)
        row.addWidget(self.b_log)
        row.addWidget(self.b_queue)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self.log_panel)
        outer.addWidget(self.bar)
        self.state = ActivityState("idle")
        self.retranslate()
        self.apply(self.state)

    def toggle_log(self) -> None:
        self.log_panel.setVisible(not self.log_panel.isVisible())

    def retranslate(self) -> None:
        self.b_log.setText(tr("activity.log"))
        self.b_queue.setText(tr("activity.open_queue"))
        self.apply(self.state)

    def apply(self, st: ActivityState) -> None:
        self.state = st
        self.dot.setProperty("state", {"busy": "busy", "ok": "ok", "error": "error"}.get(st.tone, "idle"))
        self.dot.style().unpolish(self.dot)
        self.dot.style().polish(self.dot)
        if st.tone == "idle":
            msg = tr("activity.idle")
        elif st.tone == "busy":
            op = tr(f"op.{st.current_op}") if st.current_op else tr(f"status.{st.current_status or 'pending'}")
            msg = tr("activity.running", name=st.current_name, op=op) if st.running else tr("activity.waiting", n=st.pending)
        elif st.tone == "error":
            msg = tr("activity.errors", n=st.failed)
        else:
            msg = tr("activity.done")
        self.text.setText(msg)
        busy = st.tone == "busy"
        if busy and st.indeterminate and st.running:
            self.progress.setRange(0, 0)  # honest busy indicator: nothing measurable right now
        else:
            self.progress.setRange(0, 100)
            self.progress.setValue(int(st.fraction * 100))
        self.progress.setVisible(st.total > 0)
        self.counts.setText(tr("activity.counts", finished=st.finished, total=st.total) if st.total else "")
        self.log.setPlainText("\n".join(st.log_tail))
        bar = self.log.verticalScrollBar()
        bar.setValue(bar.maximum())
