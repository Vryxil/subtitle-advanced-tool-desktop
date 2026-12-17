"""MKV subtitle track probing and extraction (mkvmerge -J + ffmpeg -c copy)."""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from pathlib import Path

from .episode_detection import extension_for_codec
from .errors import SatError
from .tools import Toolbox


@dataclass(frozen=True)
class SubtitleTrack:
    id: int
    codec_id: str  # e.g. S_TEXT/ASS
    codec: str  # human readable, e.g. SubStationAlpha
    language: str
    name: str
    type: str = "subtitles"
    default: bool = False
    forced: bool = False

    @property
    def extension(self) -> str:
        return extension_for_codec(self.codec_id)

    @property
    def label(self) -> str:
        return f"#{self.id} {self.language} {self.codec_id} {self.name}".strip()


def parse_mkvmerge_json(text: str) -> list[SubtitleTrack]:
    """Subtitle tracks from ``mkvmerge -J`` output.

    Same defaults as the original jq filter: codec ``N/A``, language ``und``,
    track name ``-`` when the property is missing.
    """
    data = json.loads(text)
    tracks: list[SubtitleTrack] = []
    for tr in data.get("tracks", []):
        if tr.get("type") != "subtitles":
            continue
        props = tr.get("properties") or {}
        tracks.append(
            SubtitleTrack(
                id=int(tr["id"]),
                codec_id=props.get("codec_id") or "N/A",
                codec=tr.get("codec") or "",
                language=props.get("language") or "und",
                name=props.get("track_name") or "-",
                type="subtitles",
                default=bool(props.get("default_track")),
                forced=bool(props.get("forced_track")),
            )
        )
    return tracks


def probe_tracks(toolbox: Toolbox, mkv: Path, cancel: threading.Event | None = None) -> list[SubtitleTrack]:
    exe = toolbox.require_mkvmerge()
    result = toolbox.run([exe, "-J", str(mkv)], cancel)
    # mkvmerge: 0 = ok, 1 = warnings (JSON still valid), 2 = error
    if result.returncode not in (0, 1):
        raise SatError("err.probe_failed", result.stderr or result.stdout, file=Path(mkv).name)
    try:
        return parse_mkvmerge_json(result.stdout)
    except (ValueError, KeyError, TypeError) as exc:
        raise SatError("err.probe_failed", f"{exc}\n{result.stdout[:500]}", file=Path(mkv).name) from exc


def extract_track(
    toolbox: Toolbox,
    mkv: Path,
    track_id: int,
    dest: Path,
    cancel: threading.Event | None = None,
) -> None:
    """``ffmpeg -y -i MKV -map 0:ID -c copy DEST -loglevel error`` (no re-encoding).

    The MKV is only ever opened for reading; *dest* must be a temporary file.
    """
    ffmpeg = toolbox.require_ffmpeg()
    result = toolbox.run(
        [ffmpeg, "-y", "-i", str(mkv), "-map", f"0:{track_id}", "-c", "copy", str(dest), "-loglevel", "error"],
        cancel,
    )
    if result.returncode != 0:
        raise SatError("err.extract_failed", result.stderr or result.stdout, file=Path(mkv).name, track=track_id)
    if not Path(dest).is_file():
        raise SatError("err.extract_failed", "ffmpeg reported success but wrote no file",
                       file=Path(mkv).name, track=track_id)
