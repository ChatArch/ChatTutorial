#!/usr/bin/env python3
"""Captions: write the SRT from the schedule, and check an SRT.

  python3 captions.py srt   schedule.json OUT.srt [--speed 1.1] [--cover 0.2]
  python3 captions.py check FILM.srt [--max-zh 18] [--min-sec 1.0] [--film FILM.mp4]

The caption text comes from the storyboard (through the schedule), never from speech recognition: the written form
is right by construction. Each caption chunk in the schedule is {"start", "end", "zh", "en"} in shot time at 1x; the
SRT maps a time t to cover + t / speed, as the assembled film does.

check: errors are an empty chunk, chunks overlapping or out of order, and with --film a chunk past the film's end;
warnings are a chunk shown less than --min-sec and a first (Chinese) line longer than --max-zh characters (18 for a
landscape film, 12 for a vertical one). Warnings are looked at, not necessarily changed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def ts(x: float) -> str:
    ms = int(round(x * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def parse_ts(s: str) -> float:
    h, m, rest = s.strip().split(":")
    sec, ms = rest.replace(".", ",").split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def write_srt(schedule: list[dict], out: Path, speed=1.0, cover=0.0) -> int:
    rows, k, t0 = [], 1, 0.0
    for sh in schedule:
        for seg in sh.get("segments", []):
            for c in seg.get("captions", []):
                lines = "\n".join(x for x in (c.get("zh", ""), c.get("en", "")) if x)
                rows.append(f"{k}\n{ts(cover + (t0 + c['start']) / speed)} --> {ts(cover + (t0 + c['end']) / speed)}\n{lines}\n")
                k += 1
        t0 += sh["dur"]
    out.write_text("\n".join(rows), encoding="utf-8")
    return k - 1


def read_srt(path: Path) -> list[tuple[float, float, list[str]]]:
    out = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").strip()):
        lines = block.strip().splitlines()
        if len(lines) >= 2 and "-->" in lines[1]:
            a, b = lines[1].split("-->")
            out.append((parse_ts(a), parse_ts(b), lines[2:]))
    return out


def check(cues, max_zh=18, min_sec=1.0, film_len=None) -> tuple[list[str], list[str]]:
    """(errors, warnings). Errors: empty, overlapping, past the film's end. Warnings: too long a line, too short a time."""
    errors, warnings = [], []
    for n, (a, b, lines) in enumerate(cues, 1):
        if b - a < min_sec - 1e-6:
            warnings.append(f"#{n} {a:.2f}s shown {b - a:.2f} s (< {min_sec})")
        if not lines or not lines[0].strip():
            errors.append(f"#{n} {a:.2f}s empty")
        elif len(lines[0].strip()) > max_zh:
            warnings.append(f"#{n} {a:.2f}s first line {len(lines[0].strip())} characters: {lines[0].strip()}")
        if n > 1 and a < cues[n - 2][1] - 1e-3:
            errors.append(f"#{n} {a:.2f}s starts before #{n - 1} ends")
        if film_len is not None and b > film_len + 0.05:
            errors.append(f"#{n} ends at {b:.2f}s, after the film ({film_len:.2f}s)")
    return errors, warnings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("srt"); p.add_argument("schedule"); p.add_argument("out")
    p.add_argument("--speed", type=float, default=1.1); p.add_argument("--cover", type=float, default=0.0)
    p = sub.add_parser("check"); p.add_argument("srt")
    p.add_argument("--max-zh", type=int, default=18); p.add_argument("--min-sec", type=float, default=1.0)
    p.add_argument("--film")
    a = ap.parse_args(argv)
    if a.cmd == "srt":
        n = write_srt(json.loads(Path(a.schedule).read_text(encoding="utf-8")), Path(a.out), a.speed, a.cover)
        print(f"{n} captions -> {a.out}")
        return 0
    film_len = None
    if a.film:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from check_film import probe

        film_len = probe(a.film).get("duration")
    cues = read_srt(Path(a.srt))
    errors, warnings = check(cues, a.max_zh, a.min_sec, film_len)
    for line in errors:
        print("error  ", line)
    for line in warnings:
        print("warning", line)
    print(f"{len(cues)} captions, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
