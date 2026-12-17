"""Recolourable SVG icons.

The SVG files use ``stroke="currentColor"``; :func:`icon` renders them in the
requested colour (QtSvg), so one icon set serves dark and light themes and
active/inactive states. Falls back to the plain file when QtSvg is missing.
"""

from __future__ import annotations

from functools import lru_cache

from PySide6.QtGui import QIcon

from ..utils.paths import icons_dir

# Mid-tones that read well on both the dark and the light theme.
NEUTRAL = "#8b93a1"
ACCENT = "#8b5cf6"
INVERSE = "#ffffff"

try:  # QtSvg ships with PySide6 but needs the Qt SVG runtime plugin
    from PySide6.QtCore import QByteArray, Qt
    from PySide6.QtGui import QPainter, QPixmap
    from PySide6.QtSvg import QSvgRenderer

    _HAVE_SVG = True
except ImportError:  # pragma: no cover - depends on the installation
    _HAVE_SVG = False


@lru_cache(maxsize=512)
def _svg_text(name: str) -> str:
    return (icons_dir() / f"{name}.svg").read_text(encoding="utf-8")


@lru_cache(maxsize=512)
def icon(name: str, color: str = NEUTRAL, size: int = 22) -> QIcon:
    """Icon ``name`` drawn with ``color`` (hex) at ``size`` px (HiDPI-safe: 2x pixmap)."""
    path = icons_dir() / f"{name}.svg"
    if not _HAVE_SVG or not path.is_file():
        return QIcon(str(path))
    svg = _svg_text(name).replace("currentColor", color)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    scale = 2  # sharp on HiDPI screens
    pix = QPixmap(size * scale, size * scale)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    renderer.render(painter)
    painter.end()
    return QIcon(pix)
