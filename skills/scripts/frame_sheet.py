#!/usr/bin/env python3
"""A contact sheet of frames from a film, to look at instead of watching it through.

  python3 frame_sheet.py FILM.mp4 OUT.png --count 24                 evenly spaced over the film
  python3 frame_sheet.py FILM.mp4 OUT.png --every 10                 one frame every 10 s
  python3 frame_sheet.py FILM.mp4 OUT.png --at 12.5,40,61.2          at these film times (s)
  python3 frame_sheet.py FILM.mp4 OUT.png --schedule schedule.json --fracs 0.35,0.72,0.97 [--speed 1.1 --cover 0.2]
                                                                     a few frames inside every shot
Options: --cols 4, --width 480 (each cell). The cells are read left to right, top to bottom; the times are printed
(and written to OUT.txt) so a cell can be traced back to its shot and sentence.

Look at every cell: text and figures colliding, captions overlapping, running off the frame or missing a glyph, and
whether the picture matches what is being said at that moment.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import ffmpeg  # noqa: E402
from check_film import probe  # noqa: E402


def times(a, duration: float) -> list[tuple[float, str]]:
    if a.at:
        return [(float(t), "") for t in a.at.split(",")]
    if a.every:
        return [(t * a.every, "") for t in range(int(duration // a.every) + 1)]
    if a.schedule:
        out, t = [], 0.0
        fracs = [float(f) for f in a.fracs.split(",")]
        for sh in json.loads(Path(a.schedule).read_text(encoding="utf-8")):
            out += [(a.cover + (t + f * sh["dur"]) / a.speed, sh["id"]) for f in fracs]
            t += sh["dur"]
        return out
    n = a.count or 12
    return [((k + 0.5) * duration / n, "") for k in range(n)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("film")
    ap.add_argument("out")
    ap.add_argument("--count", type=int)
    ap.add_argument("--every", type=float)
    ap.add_argument("--at")
    ap.add_argument("--schedule")
    ap.add_argument("--fracs", default="0.35,0.72,0.97")
    ap.add_argument("--speed", type=float, default=1.1)
    ap.add_argument("--cover", type=float, default=0.0)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--width", type=int, default=480)
    a = ap.parse_args(argv)
    ff = ffmpeg()
    duration = probe(a.film).get("duration", 0.0)
    picks = [(t, sid) for t, sid in times(a, duration) if 0 <= t < duration]
    if not picks:
        raise SystemExit("no frame times inside the film")
    with tempfile.TemporaryDirectory() as tmp:
        for k, (t, _) in enumerate(picks):
            subprocess.run([ff, "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", a.film, "-frames:v", "1",
                            "-vf", f"scale={a.width}:-2", f"{tmp}/f{k:04d}.png"], check=True)
        rows = math.ceil(len(picks) / a.cols)
        subprocess.run([ff, "-loglevel", "error", "-y", "-framerate", "1", "-i", f"{tmp}/f%04d.png",
                        "-vf", f"tile={a.cols}x{rows}:padding=6:margin=6:color=white", "-frames:v", "1", a.out], check=True)
    legend = [f"{k + 1:3d}  r{k // a.cols + 1}c{k % a.cols + 1}  {t:8.2f} s  {sid}".rstrip() for k, (t, sid) in enumerate(picks)]
    Path(a.out).with_suffix(".txt").write_text("\n".join(legend) + "\n", encoding="utf-8")
    print("\n".join(legend))
    print(f"{len(picks)} frames -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
