"""Sidebar navigation with categories; collapses to icons on narrow windows."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ...localization.translations import tr
from ..icons import ACCENT, NEUTRAL, icon

WIDE, NARROW = 232, 68


class _Entry:
    def __init__(self, key: str, tkey: str, icon_name: str, button: QPushButton, badge: QLabel) -> None:
        self.key, self.tkey, self.icon_name, self.button, self.badge = key, tkey, icon_name, button, badge


class Sidebar(QFrame):
    selected = Signal(str)
    collapse_toggled = Signal(bool)

    def __init__(self, brand_icon: str, brand_name: str) -> None:
        super().__init__()
        self.setObjectName("Sidebar")
        self.entries: dict[str, _Entry] = {}
        self._sections: list[tuple[QLabel, str]] = []
        self._current: str | None = None
        self._collapsed = False

        self.logo = QLabel()
        self.logo.setPixmap(icon_pixmap(brand_icon, 30))
        self.brand = QLabel(brand_name)
        self.brand.setObjectName("BrandName")
        self.tag = QLabel()
        self.tag.setObjectName("BrandTag")
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(self.brand)
        names.addWidget(self.tag)
        self.brand_box = QWidget()
        QHBoxLayout(self.brand_box).addLayout(names)
        self.brand_box.layout().setContentsMargins(0, 0, 0, 0)
        head = QHBoxLayout()
        head.setContentsMargins(6, 4, 6, 8)
        head.setSpacing(10)
        head.addWidget(self.logo)
        head.addWidget(self.brand_box, 1)

        self.top = QVBoxLayout()
        self.top.setSpacing(2)
        self.bottom = QVBoxLayout()
        self.bottom.setSpacing(2)
        self.toggle = QPushButton()
        self.toggle.setObjectName("SidebarToggle")
        self.toggle.clicked.connect(lambda: self.set_collapsed(not self._collapsed, user=True))

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 14, 12, 12)
        lay.setSpacing(2)
        lay.addLayout(head)
        lay.addLayout(self.top)
        lay.addStretch(1)
        lay.addLayout(self.bottom)
        lay.addWidget(self.toggle)
        self.setFixedWidth(WIDE)

    # --------------------------------------------------------------- building
    def add_section(self, tkey: str) -> None:
        label = QLabel()
        label.setObjectName("SectionLabel")
        self.top.addWidget(label)
        self._sections.append((label, tkey))

    def add_item(self, key: str, tkey: str, icon_name: str, bottom: bool = False) -> None:
        btn = QPushButton()
        btn.setObjectName("NavButton")
        btn.setIconSize(QSize(20, 20))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setProperty("active", "false")
        btn.clicked.connect(lambda _c=False, k=key: self.set_current(k, emit=True))
        badge = QLabel()
        badge.setObjectName("NavBadge")
        badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        badge.setVisible(False)
        inner = QHBoxLayout(btn)
        inner.setContentsMargins(0, 0, 10, 0)
        inner.addStretch(1)
        inner.addWidget(badge)
        (self.bottom if bottom else self.top).addWidget(btn)
        self.entries[key] = _Entry(key, tkey, icon_name, btn, badge)
        self._render(self.entries[key])

    # ------------------------------------------------------------------- state
    def current(self) -> str | None:
        return self._current

    def set_current(self, key: str, emit: bool = False) -> None:
        if key not in self.entries:
            return
        self._current = key
        for e in self.entries.values():
            self._render(e)
        if emit:
            self.selected.emit(key)

    def set_badge(self, key: str, count: int) -> None:
        e = self.entries.get(key)
        if e is not None:
            e.badge.setText(str(count))
            e.badge.setVisible(count > 0 and not self._collapsed)

    def text(self, key: str) -> str:
        return tr(self.entries[key].tkey)

    def is_collapsed(self) -> bool:
        return self._collapsed

    def set_collapsed(self, collapsed: bool, user: bool = False) -> None:
        if collapsed == self._collapsed:
            return
        self._collapsed = collapsed
        self.setFixedWidth(NARROW if collapsed else WIDE)
        self.retranslate()
        self.collapse_toggled.emit(user)

    # ------------------------------------------------------------------ render
    def _render(self, e: _Entry) -> None:
        active = e.key == self._current
        e.button.setIcon(icon(e.icon_name, ACCENT if active else NEUTRAL, 20))
        e.button.setProperty("active", "true" if active else "false")
        e.button.setProperty("collapsed", "true" if self._collapsed else "false")
        e.button.setText("" if self._collapsed else "  " + tr(e.tkey))
        e.button.setToolTip(tr(e.tkey) if self._collapsed else "")
        e.button.style().unpolish(e.button)
        e.button.style().polish(e.button)
        e.badge.setVisible(bool(e.badge.text()) and e.badge.text() != "0" and not self._collapsed)

    def retranslate(self) -> None:
        self.tag.setText(tr("brand.tagline"))
        for label, tkey in self._sections:
            label.setText(tr(tkey).upper())
            label.setVisible(not self._collapsed)
        self.brand_box.setVisible(not self._collapsed)
        for e in self.entries.values():
            self._render(e)
        self.toggle.setIcon(icon("expand" if self._collapsed else "collapse", NEUTRAL, 18))
        self.toggle.setToolTip(tr("sidebar.expand" if self._collapsed else "sidebar.collapse"))


def icon_pixmap(name: str, size: int):
    return icon(name, ACCENT, size).pixmap(size, size)
