#!/usr/bin/env python3
"""Two-pass EBU R128 loudness normalisation, then a readout of the result.

  python3 loudnorm.py IN OUT [--target -16] [--tp -2.0] [--lra 11]     a film (picture copied) or a sound file
  python3 loudnorm.py --measure FILE                                   integrated loudness and true peak only

Targets: a landscape film −16 LUFS, a vertical short −14 LUFS, an unvoiced (music only) cut about −23 LUFS. The true
peak is aimed at −2.0 dBTP so that the AAC encoder's overshoot stays under −1.5 dBTP. One pass misses the target by
0.2–1 LU, so there are always two: the first measures, the second applies the measured values linearly.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import ffmpeg  # noqa: E402


def _stats(stderr: str) -> dict:
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr, re.S)
    if not m:
        raise SystemExit("ffmpeg gave no loudnorm statistics (is there an audio stream?)")
    return json.loads(m.group(0))


def measure(path) -> tuple[float, float]:
    """Integrated loudness (LUFS) and true peak (dBTP) of a file."""
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path), "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    s = _stats(err)
    return float(s["input_i"]), float(s["input_tp"])


def normalise(src, dst, target=-16.0, tp=-2.0, lra=11.0) -> dict:
    ff = ffmpeg()
    first = subprocess.run([ff, "-hide_banner", "-i", str(src), "-af",
                            f"loudnorm=I={target}:TP={tp}:LRA={lra}:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
    m = _stats(first)
    af = (f"loudnorm=I={target}:TP={tp}:LRA={lra}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    dst = Path(dst)
    video = dst.suffix.lower() in (".mp4", ".mov", ".m4v", ".mkv")
    if video:
        codec = ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
    elif dst.suffix.lower() in (".m4a", ".aac"):
        codec = ["-vn", "-c:a", "aac", "-b:a", "192k"]
    else:
        codec = ["-vn"]
    subprocess.run([ff, "-loglevel", "error", "-y", "-i", str(src), "-af", af, "-ar", "48000", *codec, str(dst)], check=True)
    return m


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--measure", action="store_true")
    ap.add_argument("--target", type=float, default=-16.0)
    ap.add_argument("--tp", type=float, default=-2.0)
    ap.add_argument("--lra", type=float, default=11.0)
    a = ap.parse_args(argv)
    if a.measure:
        for p in a.paths:
            i, peak = measure(p)
            print(f"{p}: integrated {i:.1f} LUFS, true peak {peak:.1f} dBTP")
        return 0
    if len(a.paths) != 2:
        ap.error("give IN and OUT")
    before = normalise(a.paths[0], a.paths[1], a.target, a.tp, a.lra)
    i, peak = measure(a.paths[1])
    print(f"before {float(before['input_i']):.1f} LUFS / {float(before['input_tp']):.1f} dBTP -> "
          f"after {i:.1f} LUFS / {peak:.1f} dBTP  ({a.paths[1]})")
    ok = abs(i - a.target) <= 0.5 and peak <= -1.0
    if not ok:
        print("outside the target: check the source (clipping, long silence) and run again", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
