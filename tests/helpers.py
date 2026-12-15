"""A small example library with a fake video for the tests."""

import struct
from pathlib import Path

from chattutorial.site.scaffold import init

SRT = """1
00:00:00,500 --> 00:00:04,000
第一句。
First line.

2
00:00:04,000 --> 00:00:09,500
第二句，讲一个例子。
Second line.

3
00:00:10,000 --> 00:00:20,000
第三句。
Third line.
"""


def fake_mp4(path: Path, seconds: float) -> None:
    """An MP4 header with only ftyp and moov/mvhd: enough for mp4_duration, not playable."""
    mvhd_payload = b"\0" * 4 + b"\0" * 8 + struct.pack(">II", 1000, int(seconds * 1000)) + b"\0" * 80
    mvhd = struct.pack(">I4s", 8 + len(mvhd_payload), b"mvhd") + mvhd_payload
    moov = struct.pack(">I4s", 8 + len(mvhd), b"moov") + mvhd
    ftyp = struct.pack(">I4s", 16, b"ftyp") + b"isom\0\0\0\1"
    path.write_bytes(ftyp + moov + b"\0" * 64)


def make_library(root: Path, with_video: bool = True) -> Path:
    init(root)
    if with_video:
        fake_mp4(root / "media" / "welcome.mp4", 90.0)
        (root / "media" / "welcome.srt").write_text(SRT, encoding="utf-8")
        p = root / "lessons" / "welcome.md"
        p.write_text(p.read_text(encoding="utf-8").replace("status: making", "status: review"), encoding="utf-8")
    return root
