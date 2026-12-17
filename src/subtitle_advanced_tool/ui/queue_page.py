"""Live job queue: status, progress, details, cancel / retry."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
)

from ..core.job_queue import Job
from ..core.models import JobStatus
from ..localization.translations import tr
from .common import Page, open_folder, pipeline_text
from .components.empty_state import EmptyState
from .dialogs.log_dialog import LogDialog

COL_JOB, COL_SRC, COL_OP, COL_STATUS, COL_PROG, COL_OUT = range(6)

# status text colours (readable on both themes)
STATUS_COLORS = {JobStatus.COMPLETED: "#34d399", JobStatus.FAILED: "#f87171", JobStatus.CANCELLED: "#9ca3af"}


class QueuePage(Page):
    def __init__(self, ctx, bridge) -> None:
        super().__init__(ctx)
        self.bridge = bridge
        self.rows: dict[str, int] = {}

        self.table = QTableWidget(0, 6)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(COL_SRC, QHeaderView.ResizeMode.Stretch)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.overall = QProgressBar()
        self.overall.setRange(0, 100)
        self.overall_label = QLabel()
        self.overall_label.setObjectName("Muted")

        self.b_cancel_sel = self.button("queue.cancel_selected", danger=True)
        self.b_cancel_pending = self.button("queue.cancel_pending", danger=True)
        self.b_retry_sel = self.button("queue.retry_selected")
        self.b_retry_failed = self.button("queue.retry_failed")
        self.b_clear = self.button("queue.clear_finished")
        self.b_open = self.button("queue.open_output")
        self.b_log = self.button("queue.show_log")
        bar = QHBoxLayout()
        for b in (self.b_cancel_sel, self.b_cancel_pending, self.b_retry_sel, self.b_retry_failed, self.b_clear):
            bar.addWidget(b)
        bar.addStretch(1)
        bar.addWidget(self.b_open); bar.addWidget(self.b_log)

        self.empty = EmptyState("queue")
        self.table.setMinimumHeight(240)
        self.detail.setMinimumHeight(150)
        self.content.addLayout(self.header("queue.title", "queue.subtitle"))
        self.content.addWidget(self.overall_label)
        self.content.addWidget(self.overall)
        self.content.addLayout(bar)
        self.content.addWidget(self.empty)
        self.content.addWidget(self.table)
        self.content.addWidget(self.detail)
        self.content.addStretch(1)

        self._set_headers()
        bridge.job_event.connect(self._on_event)
        self.table.itemSelectionChanged.connect(self._show_detail)
        self.b_cancel_sel.clicked.connect(lambda: [self.ctx.queue.cancel(j.id) for j in self._selected()])
        self.b_cancel_pending.clicked.connect(self.ctx.queue.cancel_pending)
        self.b_retry_sel.clicked.connect(lambda: [self.ctx.queue.retry(j.id) for j in self._selected()])
        self.b_retry_failed.clicked.connect(self.ctx.queue.retry_failed)
        self.b_clear.clicked.connect(self._clear_finished)
        self.b_open.clicked.connect(self._open_output)
        self.b_log.clicked.connect(lambda: LogDialog(self).exec())
        self.empty.set_texts(tr("queue.empty"))
        self._refresh_summary()
        self._show_detail()

    def _set_headers(self) -> None:
        keys = ["queue.col_job", "queue.col_source", "queue.col_op", "queue.col_status", "queue.col_progress", "queue.col_output"]
        self.table.setHorizontalHeaderLabels([tr(k) for k in keys])

    def retranslate(self) -> None:
        super().retranslate()
        self._set_headers()
        self.empty.set_texts(tr("queue.empty"))
        for job in self.ctx.queue.jobs():
            self._update_row(job)
        self._refresh_summary()
        self._show_detail()

    # ---------------------------------------------------------------- events
    def _on_event(self, event: str, job_id: str) -> None:
        if event == "removed":
            self._rebuild()
        else:
            job = self.ctx.queue.get(job_id)
            if job is not None:
                self._update_row(job)
        self._refresh_summary()
        if event != "removed" and self._selected_ids() == [job_id]:
            self._show_detail()

    def _rebuild(self) -> None:
        self.table.setRowCount(0)
        self.rows.clear()
        for job in self.ctx.queue.jobs():
            self._update_row(job)
        self._show_detail()

    def _update_row(self, job: Job) -> None:
        row = self.rows.get(job.id)
        if row is None:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.rows[job.id] = row
            self.table.setCellWidget(row, COL_PROG, QProgressBar())
        op = tr(f"op.{job.current_op}") if job.current_op else pipeline_text(job.spec.ops)
        cells = {
            COL_JOB: job.id,
            COL_SRC: job.spec.display_name,
            COL_OP: op,
            COL_STATUS: tr(f"status.{job.status.value}"),
            COL_OUT: job.output.name if job.output else "",
        }
        for col, text in cells.items():
            item = self.table.item(row, col)
            if item is None:
                item = QTableWidgetItem()
                item.setData(Qt.ItemDataRole.UserRole, job.id)
                self.table.setItem(row, col, item)
            item.setText(text)
            if col == COL_STATUS:
                color = STATUS_COLORS.get(job.status)
                item.setForeground(QBrush(QColor(color))) if color else None
        bar = self.table.cellWidget(row, COL_PROG)
        frac = job.progress
        if frac is None:  # not measurable: show an honest "busy" bar instead of a made-up percentage
            bar.setRange(0, 0)
        else:
            bar.setRange(0, 100)
            bar.setValue(int(frac * 100))

    def _selected_ids(self) -> list[str]:
        ids: list[str] = []
        for row in sorted({i.row() for i in self.table.selectedItems()}):
            item = self.table.item(row, COL_JOB)
            if item is not None:
                ids.append(item.data(Qt.ItemDataRole.UserRole))
        return ids

    def _selected(self) -> list[Job]:
        return [j for j in (self.ctx.queue.get(i) for i in self._selected_ids()) if j is not None]

    # --------------------------------------------------------------- details
    def _show_detail(self) -> None:
        jobs = self._selected()
        self.b_open.setEnabled(any(j.output for j in jobs))
        if not jobs:
            self.detail.setPlainText(tr("queue.select_hint"))
            return
        j = jobs[0]
        lines = [
            tr("queue.d_source", path=str(j.spec.source)),
            tr("queue.d_ops", ops=pipeline_text(j.spec.ops)),
            tr("queue.d_status", status=tr(f"status.{j.status.value}"), attempts=j.attempts),
        ]
        if j.output:
            lines.append(tr("queue.d_output", path=str(j.output)))
        if j.error:
            lines.append(tr("queue.d_error", error=j.error.text()))
        if j.log:
            lines += ["", tr("queue.d_log")] + [f"  {x}" for x in j.log]
        if j.error_detail:
            lines += ["", tr("queue.d_detail"), j.error_detail[:4000]]
        self.detail.setPlainText("\n".join(lines))

    def _refresh_summary(self) -> None:
        s = self.ctx.queue.summary()
        self.empty.setVisible(s["total"] == 0)
        self.table.setVisible(s["total"] > 0)
        self.detail.setVisible(s["total"] > 0)
        self.overall.setValue(int(s["fraction"] * 100))
        self.overall_label.setText(
            tr("queue.overall", finished=s["finished"], total=s["total"], failed=s["failed"], cancelled=s["cancelled"])
        )
        self.b_retry_failed.setEnabled(s["failed"] > 0)
        self.b_cancel_pending.setEnabled(s["pending"] > 0)
        self.b_clear.setEnabled(s["finished"] > 0)

    def _clear_finished(self) -> None:
        self.ctx.queue.clear_finished()

    def _open_output(self) -> None:
        for j in self._selected():
            if j.output:
                open_folder(j.output.parent)
                return
