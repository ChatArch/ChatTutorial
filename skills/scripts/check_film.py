#!/usr/bin/env python3
"""The checks a finished film passes before anyone is asked to watch it.

  python3 check_film.py FILM.mp4 [--schedule schedule.json --speed 1.1 --cover 0.2] [--fixed-layout] [--target -16]

- Format: length, size, frame rate, codecs, and whether the index (moov) comes before the data (faststart), which a
  browser needs to start playing before the whole file has arrived.
- Sound: integrated loudness and true peak (target −16 LUFS, peak at most −1 dBTP), the spread of the 0.5 s level,
  and the five quietest moments, to find a dead stretch.
- With --schedule: the film's length against the schedule's (cover + total / speed), and every cut between two shots,
  compared one frame before and one after (rows 45–440 of a 960×540 scale: the picture without the caption strip).
  --fixed-layout: the film keeps one layout across cuts, so any changed pixel at a cut is a jump and fails the check.
Exit status 1 when a check fails.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import ffmpeg  # noqa: E402


def probe(path) -> dict:
    """Length, size, frame rate and codecs, read from ffmpeg's own description of the file."""
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    info = {}
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    if m:
        info["duration"] = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    v = re.search(r"Stream #\S+.*Video: (\w+).*?, (\d{2,5})x(\d{2,5})[^\n]*?, ([\d.]+) fps", err)
    if v:
        info.update(video=v[1], width=int(v[2]), height=int(v[3]), fps=float(v[4]))
    au = re.search(r"Stream #\S+.*Audio: (\w+)[^\n]*?, (\d+) Hz", err)
    if au:
        info.update(audio=au[1], rate=int(au[2]))
    return info


def faststart(path) -> bool | None:
    """True when the top-level moov atom comes before mdat."""
    with open(path, "rb") as f:
        while True:
            head = f.read(8)
            if len(head) < 8:
                return None
            size, kind = struct.unpack(">I4s", head)
            if size == 1:
                size = struct.unpack(">Q", f.read(8))[0]
                body = size - 16
            elif size == 0:
                return None
            else:
                body = size - 8
            if kind == b"moov":
                return True
            if kind == b"mdat":
                return False
            f.seek(body, 1)


def loudness(path) -> tuple[float | None, float | None]:
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true:framelog=quiet",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)
    return (float(i[-1]) if i else None, float(p[-1]) if p else None)


def envelope(path):
    import numpy as np

    raw = subprocess.run([ffmpeg(), "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(float) / 32768
    k = 4000
    return 20 * np.log10(np.sqrt((x[: len(x) // k * k].reshape(-1, k) ** 2).mean(1)) + 1e-9)


def frame(path, t):
    import numpy as np

    out = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(path), "-frames:v", "1",
                          "-vf", "scale=960:540", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(540, 960).astype(int)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("film")
    ap.add_argument("--schedule")
    ap.add_argument("--speed", type=float, default=1.1)
    ap.add_argument("--cover", type=float, default=0.0, help="seconds of cover image before the first shot")
    ap.add_argument("--fixed-layout", action="store_true")
    ap.add_argument("--target", type=float, default=-16.0)
    a = ap.parse_args(argv)
    fails = []
    info = probe(a.film)
    fs = faststart(a.film)
    print(f"{a.film}: {info.get('duration', 0):.2f} s, {info.get('width')}x{info.get('height')}, {info.get('fps')} fps, "
          f"{info.get('video')} + {info.get('audio')} {info.get('rate')} Hz, faststart {fs}")
    if fs is not True:
        fails.append("index (moov) is not at the start: remux with -movflags +faststart")
    lufs, peak = loudness(a.film)
    print(f"loudness {lufs} LUFS, true peak {peak} dBFS (target {a.target}, peak at most -1)")
    if lufs is None or abs(lufs - a.target) > 0.5:
        fails.append(f"loudness {lufs} LUFS, target {a.target}")
    if peak is None or peak > -1.0:
        fails.append(f"true peak {peak}")
    try:
        import numpy as np

        v = envelope(a.film)[2:-2]
        print("0.5 s level dB p10/p50/p90/min:", np.percentile(v, [10, 50, 90]).round(1).tolist(), round(float(v.min()), 1))
        print("quietest moments (s):", ((np.argsort(v)[:5] + 2) * 0.5).tolist())
    except ImportError:
        print("(numpy not installed: level spread and cut comparison skipped)")
        np = None
    if a.schedule:
        sched = json.loads(Path(a.schedule).read_text(encoding="utf-8"))
        total = sum(s["dur"] for s in sched)
        want = a.cover + total / a.speed
        got = info.get("duration", 0)
        print(f"length {got:.2f} s, schedule says {want:.2f} s")
        if abs(got - want) > 0.25:
            fails.append(f"length {got:.2f} s differs from the schedule's {want:.2f} s")
        if np is not None:
            t, cuts, moved = 0.0, 0, []
            for a_, b_ in zip(sched, sched[1:]):
                t += a_["dur"]
                at = a.cover + t / a.speed
                n = int((np.abs(frame(a.film, at - 0.05)[45:440] - frame(a.film, at + 0.02)[45:440]) > 40).sum())
                cuts += 1
                if n:
                    moved.append((a_["id"], b_["id"], n))
            print(f"cuts: {cuts - len(moved)} of {cuts} without a change" + (f"; changed pixels at {moved}" if moved else ""))
            if a.fixed_layout and moved:
                fails.append(f"{len(moved)} cuts jump in a fixed layout")
    for f in fails:
        print("FAIL", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
