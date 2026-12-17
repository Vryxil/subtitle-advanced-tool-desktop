"""Profiles: reusable operation sequences, extraction rules and output folders."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)

from ..core.batch_manager import TrackSelector
from ..localization.translations import tr
from .components.card import Card
from .components.collapsible import CollapsibleSection
from ..profiles.profile_manager import ProfileError
from .common import OpSequenceEditor, OutputDirWidget, Page, TrackSelectorWidget, confirm, info, warn


class ProfilesPage(Page):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.current_id: str | None = None

        self.list = QListWidget()
        self.b_new = self.button("profiles.new")
        self.b_dup = self.button("profiles.duplicate")
        self.b_del = self.button("profiles.delete", danger=True)
        left = QVBoxLayout()
        left.addWidget(self.list, 1)
        row = QHBoxLayout()
        for b in (self.b_new, self.b_dup, self.b_del):
            row.addWidget(b)
        left.addLayout(row)

        self.name_label = QLabel()
        self.name = QLineEdit()
        name_row = QHBoxLayout()
        name_row.addWidget(self.name_label); name_row.addWidget(self.name, 1)
        self.ops = OpSequenceEditor()
        self.selector = TrackSelectorWidget()
        self.output = OutputDirWidget(ctx)
        self.status = QLabel()
        self.status.setObjectName("Muted")
        self.b_save = self.button("profiles.save", primary=True)
        self.b_apply = self.button("profiles.apply")
        buttons = QHBoxLayout()
        buttons.addWidget(self.status, 1); buttons.addWidget(self.b_apply); buttons.addWidget(self.b_save)
        self.g_form = Card()
        self.g_form.add_layout(name_row); self.g_form.add(self.ops)
        adv = CollapsibleSection()  # advanced: tracks and output folder
        adv.add(self.selector); adv.add(self.output)
        self.adv = adv
        self.g_form.add(adv)
        self.g_form.add_layout(buttons)
        self.list.setMinimumHeight(260)

        body = QHBoxLayout()
        body.addLayout(left, 2); body.addWidget(self.g_form, 5)
        body.setSpacing(16)
        self.content.addLayout(self.header("profiles.title", "profiles.subtitle"))
        self.content.addLayout(body)
        self.content.addStretch(1)

        self.bind(self.g_form.set_title, "profiles.details")
        self.bind(self.adv.set_title, "adv.title")
        self.bind(self.name_label.setText, "profiles.name")
        self.list.currentItemChanged.connect(lambda *_: self._select())
        self.b_new.clicked.connect(self._new)
        self.b_dup.clicked.connect(self._duplicate)
        self.b_del.clicked.connect(self._delete)
        self.b_save.clicked.connect(self._save)
        self.b_apply.clicked.connect(self._apply)
        self.apply_requested = None  # set by the main window: callable(profile_id)
        self.refresh()
        if ctx.profiles.load_errors:
            self.status.setText(tr("profiles.load_warning", error="; ".join(ctx.profiles.load_errors)[:200]))

    def retranslate(self) -> None:
        super().retranslate()
        for w in (self.ops, self.selector, self.output):
            w.retranslate()
        self.refresh(self.current_id)

    def on_show(self) -> None:
        self.refresh(self.current_id)

    def refresh(self, select_id: str | None = None) -> None:
        self.list.blockSignals(True)
        self.list.clear()
        for p in self.ctx.profiles.list():
            item = QListWidgetItem(p.name)
            item.setData(Qt.ItemDataRole.UserRole, p.id)
            self.list.addItem(item)
        self.list.blockSignals(False)
        target = 0
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.ItemDataRole.UserRole) == select_id:
                target = i
        if self.list.count():
            self.list.setCurrentRow(target)
        self._select()

    def _select(self) -> None:
        item = self.list.currentItem()
        profile = self.ctx.profiles.get(item.data(Qt.ItemDataRole.UserRole)) if item is not None else None
        self.current_id = profile.id if profile else None
        has = profile is not None
        for w in (self.b_dup, self.b_del, self.b_save, self.b_apply, self.name):
            w.setEnabled(has)
        if profile is None:
            self.name.setText("")
            self.ops.set_ops([])
            return
        self.name.setText(profile.name)
        self.ops.set_ops(profile.ops)
        self.selector.set_selector(profile.selector)
        self.output.set_value(profile.output_dir)
        self.status.setText("")

    def _new(self) -> None:
        base, n, name = tr("profiles.new_name"), 1, tr("profiles.new_name")
        existing = {p.name.lower() for p in self.ctx.profiles.list()}
        while name.lower() in existing:
            n += 1
            name = f"{base} {n}"
        try:
            p = self.ctx.profiles.create(name, [], TrackSelector(), "")
        except ProfileError as exc:
            warn(self, "profiles.invalid_title", tr("profiles.invalid_text", error=str(exc)))
            return
        self.refresh(p.id)

    def _duplicate(self) -> None:
        if self.current_id is None:
            return
        try:
            p = self.ctx.profiles.duplicate(self.current_id, tr("profiles.copy_suffix"))
        except ProfileError as exc:
            warn(self, "profiles.invalid_title", tr("profiles.invalid_text", error=str(exc)))
            return
        self.refresh(p.id)

    def _delete(self) -> None:
        profile = self.ctx.profiles.get(self.current_id) if self.current_id else None
        if profile is None:
            return
        if confirm(self, "profiles.delete_title", tr("profiles.delete_confirm", name=profile.name)):
            self.ctx.profiles.delete(profile.id)
            self.refresh()

    def _save(self) -> None:
        if self.current_id is None:
            return
        try:
            p = self.ctx.profiles.update(
                self.current_id, name=self.name.text(), ops=self.ops.ops(),
                selector=self.selector.selector(), output_dir=self.output.value(),
            )
        except (ProfileError, ValueError) as exc:
            warn(self, "profiles.invalid_title", tr("profiles.invalid_text", error=str(exc)))
            return
        self.refresh(p.id)
        self.status.setText(tr("profiles.saved"))

    def _apply(self) -> None:
        if self.current_id is not None and self.apply_requested is not None:
            self.apply_requested(self.current_id)
