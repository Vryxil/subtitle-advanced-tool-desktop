"""Visual pipeline: numbered step cards (reorder / remove) + chips to add steps.

Drop-in replacement of the former two-list editor: same public API
(``ops()``, ``set_ops()``, ``changed``, ``set_enabled_editing()``,
``retranslate()``). It holds no business rules; it only edits a list of
operation keys.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ...core.operations import ALL_OPS
from ...localization.translations import tr
from ..icons import NEUTRAL, icon
from ..op_meta import OP_ICONS, op_desc_key, op_name_key

CHIP_COLUMNS = 3


class StepCard(QFrame):
    move_up = Signal()
    move_down = Signal()
    remove = Signal()

    def __init__(self, index: int, op: str, first: bool, last: bool, editable: bool) -> None:
        super().__init__()
        self.op = op
        self.setObjectName("StepCard")
        badge = QLabel(str(index))
        badge.setObjectName("StepIndex")
        badge.setFixedSize(22, 22)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        glyph = QLabel()
        glyph.setPixmap(icon(OP_ICONS.get(op, "file"), NEUTRAL, 20).pixmap(20, 20))
        name = QLabel(tr(op_name_key(op)))
        name.setObjectName("StepName")
        desc = QLabel(tr(op_desc_key(op)))
        desc.setObjectName("Muted")
        desc.setWordWrap(True)
        text = QVBoxLayout()
        text.setSpacing(1)
        text.addWidget(name)
        text.addWidget(desc)
        self.b_up = self._tool("arrow-up", tr("seq.up"), not first and editable, self.move_up)
        self.b_down = self._tool("arrow-down", tr("seq.down"), not last and editable, self.move_down)
        self.b_remove = self._tool("close", tr("seq.remove"), editable, self.remove)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 10, 8, 10)
        row.setSpacing(10)
        row.addWidget(badge)
        row.addWidget(glyph)
        row.addLayout(text, 1)
        for b in (self.b_up, self.b_down, self.b_remove):
            row.addWidget(b)

    @staticmethod
    def _tool(icon_name: str, tip: str, enabled: bool, signal) -> QPushButton:
        b = QPushButton()
        b.setObjectName("IconButton")
        b.setIcon(icon(icon_name, NEUTRAL, 16))
        b.setToolTip(tip)
        b.setEnabled(enabled)
        b.clicked.connect(lambda: signal.emit())
        return b


class PipelineEditor(QWidget):
    changed = Signal()

    def __init__(self, allowed: tuple[str, ...] = ALL_OPS) -> None:
        super().__init__()
        self._allowed = tuple(allowed)
        self._ops: list[str] = []
        self._editable = True
        self.cards: list[StepCard] = []
        self.chips: dict[str, QPushButton] = {}

        self.steps_layout = QVBoxLayout()
        self.steps_layout.setSpacing(8)
        self.empty = QLabel()
        self.empty.setObjectName("PipelineEmpty")
        self.empty.setWordWrap(True)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.add_label = QLabel()
        self.add_label.setObjectName("Eyebrow")
        self.chip_grid = QGridLayout()
        self.chip_grid.setHorizontalSpacing(8)
        self.chip_grid.setVerticalSpacing(8)
        for op in self._allowed:
            chip = QPushButton()
            chip.setObjectName("Chip")
            chip.setIcon(icon("plus", NEUTRAL, 14))
            chip.clicked.connect(lambda _c=False, o=op: self.add_op(o))
            self.chips[op] = chip

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)
        outer.addWidget(self.empty)
        outer.addLayout(self.steps_layout)
        outer.addWidget(self.add_label)
        outer.addLayout(self.chip_grid)
        self.retranslate()

    # ------------------------------------------------------------------ API
    def ops(self) -> list[str]:
        return list(self._ops)

    def set_ops(self, ops: list[str]) -> None:
        clean: list[str] = []
        for o in ops:
            if o in self._allowed and o not in clean:  # each step at most once, as before
                clean.append(o)
        self._ops = clean
        self._rebuild()
        self.changed.emit()

    def set_enabled_editing(self, enabled: bool) -> None:
        self._editable = bool(enabled)
        self._rebuild()

    def add_op(self, op: str) -> None:
        if self._editable and op in self._allowed and op not in self._ops:
            self._ops.append(op)
            self._rebuild()
            self.changed.emit()

    def remove_at(self, index: int) -> None:
        if self._editable and 0 <= index < len(self._ops):
            del self._ops[index]
            self._rebuild()
            self.changed.emit()

    def move(self, index: int, delta: int) -> None:
        new = index + delta
        if self._editable and 0 <= index < len(self._ops) and 0 <= new < len(self._ops):
            self._ops[index], self._ops[new] = self._ops[new], self._ops[index]
            self._rebuild()
            self.changed.emit()

    def retranslate(self) -> None:
        self.empty.setText(tr("pipe.empty"))
        self.add_label.setText(tr("pipe.add").upper())
        for op, chip in self.chips.items():
            chip.setText(tr(op_name_key(op)))
            chip.setToolTip(tr(op_desc_key(op)))
        self._rebuild()

    # -------------------------------------------------------------- internals
    def _rebuild(self) -> None:
        for card in self.cards:
            self.steps_layout.removeWidget(card)
            card.setParent(None)
            card.deleteLater()
        self.cards = []
        last = len(self._ops) - 1
        for i, op in enumerate(self._ops):
            card = StepCard(i + 1, op, i == 0, i == last, self._editable)
            card.move_up.connect(lambda i=i: self.move(i, -1))
            card.move_down.connect(lambda i=i: self.move(i, 1))
            card.remove.connect(lambda i=i: self.remove_at(i))
            self.steps_layout.addWidget(card)
            self.cards.append(card)
        self.empty.setVisible(not self._ops)
        pending = [op for op in self._allowed if op not in self._ops]
        for chip in self.chips.values():  # re-pack remaining chips in a tidy grid
            self.chip_grid.removeWidget(chip)
            chip.setVisible(False)
        for n, op in enumerate(pending):
            chip = self.chips[op]
            self.chip_grid.addWidget(chip, n // CHIP_COLUMNS, n % CHIP_COLUMNS)
            chip.setVisible(True)
            chip.setEnabled(self._editable)
        self.add_label.setVisible(bool(pending))
