"""Media helpers without external tools: the length of an MP4 file and the cues of an SRT file."""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass
from pathlib import Path


def mp4_duration(path: str | Path) -> float | None:
    """Length in seconds from the ``moov/mvhd`` box of an MP4/MOV file; ``None`` if it cannot be read."""
    with open(path, "rb") as f:
        return _find_mvhd(f, 0, Path(path).stat().st_size)


def _find_mvhd(f, start: int, end: int) -> float | None:
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        head = f.read(8)
        if len(head) < 8:
            return None
        size, kind = struct.unpack(">I4s", head)
        header = 8
        if size == 1:
            size = struct.unpack(">Q", f.read(8))[0]
            header = 16
        elif size == 0:
            size = end - pos
        if size < header:
            return None
        if kind == b"moov":
            return _find_mvhd(f, pos + header, pos + size)
        if kind == b"mvhd":
            version = f.read(1)[0]
            f.read(3)
            if version == 1:
                f.read(16)
                scale, length = struct.unpack(">IQ", f.read(12))
            else:
                f.read(8)
                scale, length = struct.unpack(">II", f.read(8))
            return length / scale if scale else None
        pos += size
    return None


@dataclass
class Cue:
    index: int          # 0-based position in the file
    start: float
    end: float
    text: str           # first text line
    extra: str          # remaining lines (for example a translation), joined by spaces


_TS = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})")


def _ts(s: str) -> float:
    m = _TS.search(s)
    if not m:
        raise ValueError(s)
    h, mi, se, ms = m.groups()
    return int(h) * 3600 + int(mi) * 60 + int(se) + int(ms.ljust(3, "0")) / 1000


def parse_srt(text: str) -> list[Cue]:
    """Cues of an SRT text. Each block: number, ``start --> end``, then one or more text lines."""
    cues: list[Cue] = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("﻿", "").strip()):
        lines = [ln for ln in block.split("\n") if ln.strip()]
        k = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if k is None:
            continue
        a, b = lines[k].split("-->", 1)
        try:
            start, end = _ts(a), _ts(b)
        except ValueError:
            continue
        rest = lines[k + 1:]
        cues.append(Cue(index=len(cues), start=round(start, 3), end=round(end, 3),
                        text=rest[0].strip() if rest else "", extra=" ".join(x.strip() for x in rest[1:])))
    return cues


def read_srt(path: str | Path | None) -> list[Cue]:
    if not path:
        return []
    return parse_srt(Path(path).read_text(encoding="utf-8"))
