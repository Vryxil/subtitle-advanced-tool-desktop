"""Design tokens: the only place where colours, radii and type sizes are defined.

QSS files in ``resources/styles`` refer to them as ``@name``; Python code can read
them with :func:`palette` (e.g. to recolour icons).
"""

from __future__ import annotations

from typing import Mapping

DARK: Mapping[str, str] = {
    # surfaces (darkest -> lightest)
    "bg0": "#0b0c10", "bg1": "#10121a", "surface": "#151823", "surface2": "#1b1f2c", "surface3": "#252a3a",
    # lines
    "border": "#262b3a", "border_strong": "#363d52",
    # text
    "text": "#e8eaf0", "text2": "#a5abbd", "muted": "#6d7488",
    # brand: violet -> blue
    "violet": "#8b5cf6", "violet_h": "#a78bfa", "blue": "#3b82f6", "blue_h": "#60a5fa",
    "on_accent": "#ffffff", "accent_soft": "rgba(139, 92, 246, 0.16)", "accent_line": "rgba(139, 92, 246, 0.55)",
    # semantic
    "success": "#34d399", "danger": "#f87171", "warning": "#fbbf24",
    "success_soft": "rgba(52, 211, 153, 0.14)", "danger_soft": "rgba(248, 113, 113, 0.14)",
    "warning_soft": "rgba(251, 191, 36, 0.14)", "info_soft": "rgba(59, 130, 246, 0.14)",
    "overlay": "rgba(0, 0, 0, 0.35)",
}

LIGHT: Mapping[str, str] = {
    "bg0": "#f4f5fa", "bg1": "#ffffff", "surface": "#ffffff", "surface2": "#f0f2f9", "surface3": "#e5e8f3",
    "border": "#e1e4ef", "border_strong": "#c9cfe0",
    "text": "#141622", "text2": "#4a5066", "muted": "#7b8197",
    "violet": "#7c3aed", "violet_h": "#8b5cf6", "blue": "#2563eb", "blue_h": "#3b82f6",
    "on_accent": "#ffffff", "accent_soft": "rgba(124, 58, 237, 0.10)", "accent_line": "rgba(124, 58, 237, 0.5)",
    "success": "#059669", "danger": "#dc2626", "warning": "#b45309",
    "success_soft": "rgba(5, 150, 105, 0.10)", "danger_soft": "rgba(220, 38, 38, 0.10)",
    "warning_soft": "rgba(180, 83, 9, 0.10)", "info_soft": "rgba(37, 99, 235, 0.10)",
    "overlay": "rgba(20, 22, 34, 0.15)",
}

# geometry / type (px)
METRICS: Mapping[str, str] = {
    "r_sm": "6px", "r_md": "10px", "r_lg": "14px",
    "fs_xs": "11px", "fs_sm": "12px", "fs_md": "13px", "fs_lg": "15px", "fs_xl": "20px", "fs_xxl": "28px",
}

FONT_CANDIDATES = ("Inter", "Inter Variable", "SF Pro Text", "Noto Sans", "Cantarell", "Ubuntu", "DejaVu Sans")

THEMES = {"dark": DARK, "light": LIGHT}


def palette(theme: str = "dark") -> Mapping[str, str]:
    return THEMES.get(theme, DARK)


def pick_font(available: list[str] | None) -> str:
    """First preferred family that is installed (``sans-serif`` when none is known)."""
    have = {a.lower() for a in (available or [])}
    for fam in FONT_CANDIDATES:
        if fam.lower() in have:
            return fam
    return "sans-serif"
