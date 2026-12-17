"""Episode-number detection and subtitle extension rules of the original tool."""

from __future__ import annotations

import re
from pathlib import Path

# Verbatim from the original grep -oP, alternatives in the same order. PCRE's
# \d is ASCII-only without UCP, hence re.ASCII. grep -o prints every match;
# the script keeps the first (head -n 1), i.e. the leftmost one.
_EPISODE_RE = re.compile(
    r"(?<= - )\d{2,4}(?=\D|$)"
    r"|(?<=[eE])\d{2,4}(?=\D|$)"
    r"|(?<=_)\d{2,4}(?=\D)"
    r"|(?<=\[)\d{2,3}(?=\])",
    re.ASCII,
)

IMAGE_SUBTITLE_EXTENSIONS = (".sup", ".sub")


def detect_episode(filename: str) -> str | None:
    """Episode number found in *filename* (a name, not a path), or None."""
    match = _EPISODE_RE.search(Path(filename).name)
    return match.group(0) if match else None


def episode_or_stem(filename: str) -> str:
    """Detected episode, or the file name without extension (legacy fallback)."""
    name = Path(filename).name
    return detect_episode(name) or Path(name).stem


def extension_for_codec(codec_id: str) -> str:
    """Output extension for a Matroska codec id (legacy ``case`` block).

    Case-sensitive on purpose, exactly like the shell globs.
    """
    if "ASS" in codec_id or "SSA" in codec_id:
        return ".ass"
    if "PGS" in codec_id:
        return ".sup"
    if "VOBSUB" in codec_id:
        return ".sub"
    if "SubRip" in codec_id or "SRT" in codec_id:
        return ".srt"
    return ".srt"


def is_image_extension(ext: str) -> bool:
    return ext.lower() in IMAGE_SUBTITLE_EXTENSIONS


def suggest_output_name(source_name: str, codec_id: str, episode: str | None = None) -> str:
    """``<episode or stem><ext>`` as the legacy ``FINAL_NAME``."""
    base = (episode or "").strip() or episode_or_stem(source_name)
    return base + extension_for_codec(codec_id)
