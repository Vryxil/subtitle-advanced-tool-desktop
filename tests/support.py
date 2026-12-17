"""Shared helpers for the test-suite.

The sandbox used to develop the project has neither PySide6, pysubs2 nor
mkvmerge. When the real libraries are missing, small test doubles from
``tests/fakes`` are used; on a real Arch system the real ones win.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
FAKES = Path(__file__).resolve().parent / "fakes"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
for _mod in ("pysubs2", "PySide6"):
    if importlib.util.find_spec(_mod) is None and str(FAKES) not in sys.path:
        sys.path.append(str(FAKES))

from subtitle_advanced_tool.core.tools import CommandResult, Toolbox  # noqa: E402

SAMPLE_ASS = """[Script Info]
Title: Test
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
Original Script: someone

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Outline, Shadow, BorderStyle, Alignment
Style: Default,Comic Sans,30,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,1,1,1,2
Style: Sign,Arial,30,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,1,1,1,8
Style: OP,Arial,30,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,1,1,1,2

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:01.00,0:00:03.00,Default,,0,0,0,,{\\b1}Hello there{\\b0}
Dialogue: 0,0:00:01.00,0:00:03.00,Default,,0,0,0,,{\\b1}Hello there{\\b0}
Dialogue: 0,0:00:04.00,0:00:05.00,Default,,0,0,0,,[door slams]
Dialogue: 0,0:00:06.00,0:00:08.00,Default,,0,0,0,,JOHN: How are you?\\N(laughs)
Dialogue: 0,0:00:09.00,0:00:10.00,Sign,,0,0,0,,{\\pos(100,100)}SIGN
Dialogue: 0,0:00:11.00,0:00:12.00,OP,,0,0,0,,{\\k10}a{\\k10}b{\\k10}c
Comment: 0,0:00:13.00,0:00:14.00,Default,,0,0,0,,a comment
Dialogue: 0,0:00:15.00,0:00:16.00,Default,,0,0,0,,♪ la la ♪
"""

SAMPLE_SRT = """1
00:00:01,000 --> 00:00:03,000
Hello there

2
00:00:04,000 --> 00:00:05,000
[door slams]

3
00:00:06,000 --> 00:00:08,000
JOHN: How are you?
"""

MKV_JSON = {
    "tracks": [
        {"id": 0, "type": "video", "codec": "AVC", "properties": {"codec_id": "V_MPEG4/ISO/AVC"}},
        {"id": 1, "type": "audio", "codec": "AAC", "properties": {"codec_id": "A_AAC"}},
        {"id": 2, "type": "subtitles", "codec": "SubStationAlpha",
         "properties": {"codec_id": "S_TEXT/ASS", "language": "eng", "track_name": "English"}},
        {"id": 3, "type": "subtitles", "codec": "SubRip/SRT",
         "properties": {"codec_id": "S_TEXT/UTF8", "language": "spa", "track_name": "Español"}},
        {"id": 4, "type": "subtitles", "codec": "HDMV PGS",
         "properties": {"codec_id": "S_HDMV/PGS", "language": "jpn"}},
    ]
}


class FakeRunner:
    """Emulates mkvmerge / ffmpeg: no real binaries, deterministic outputs."""

    def __init__(self, mkv_json=None, fail_on=None, delay_event=None):
        self.mkv_json = MKV_JSON if mkv_json is None else mkv_json
        self.fail_on = fail_on  # substring of argv that makes the call fail
        self.calls: list[list[str]] = []
        self.delay_event = delay_event  # block until set (cancel tests)
        self._lock = threading.Lock()

    def __call__(self, args, cancel=None, timeout=None):
        argv = [str(a) for a in args]
        with self._lock:
            self.calls.append(argv)
        if self.delay_event is not None and Path(argv[0]).name == "ffmpeg":  # only the long-running tool blocks
            while not self.delay_event.is_set():
                if cancel is not None and cancel.is_set():
                    from subtitle_advanced_tool.core.errors import CancelledError
                    raise CancelledError()
                self.delay_event.wait(0.01)
        if self.fail_on and any(self.fail_on in a for a in argv):
            return CommandResult(argv, 1, "", "simulated failure")
        exe = Path(argv[0]).name
        if exe == "mkvmerge":
            return CommandResult(argv, 0, json.dumps(self.mkv_json), "")
        if exe == "ffmpeg":
            dest = Path(argv[argv.index("-i") + 2] if "-map" not in argv else argv[argv.index("copy") + 1])
            if "-map" in argv:  # extraction
                idx = int(argv[argv.index("-map") + 1].split(":")[1])
                codec = next(t["properties"]["codec_id"] for t in self.mkv_json["tracks"] if t["id"] == idx)
                dest.write_text(SAMPLE_ASS if codec.endswith("ASS") else SAMPLE_SRT, encoding="utf-8")
            else:  # conversion srt/vtt -> ass
                src = Path(argv[argv.index("-i") + 1])
                dest.write_text(SAMPLE_ASS if src.suffix == ".ass" else _srt_to_ass(src), encoding="utf-8")
            return CommandResult(argv, 0, "", "")
        return CommandResult(argv, 127, "", "unknown tool")


def _srt_to_ass(src: Path) -> str:
    import pysubs2

    subs = pysubs2.load(str(src))
    tmp = src.with_suffix(".conv.ass")
    subs.save(str(tmp))
    text = tmp.read_text(encoding="utf-8")
    tmp.unlink()
    return text


def fake_toolbox(**kw) -> Toolbox:
    return Toolbox("/usr/bin/ffmpeg", "/usr/bin/mkvmerge", FakeRunner(**kw))


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="sat-test-")
        self.tmp = Path(self._tmp)
        self.addCleanup(shutil.rmtree, self._tmp, ignore_errors=True)

    def write(self, rel: str, content: str = "x") -> Path:
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p
