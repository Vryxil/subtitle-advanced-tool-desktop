"""Presentation metadata of the operations (icons + translation keys). No Qt."""

from __future__ import annotations

OP_ICONS = {
    "extract": "extract",
    "convert": "convert",
    "purify": "sparkles",
    "styles": "layers",
    "sdh": "eraser",
}


def op_name_key(op: str) -> str:
    return f"op.{op}"


def op_desc_key(op: str) -> str:
    return f"opdesc.{op}"
