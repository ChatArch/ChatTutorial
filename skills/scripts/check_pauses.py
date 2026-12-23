#!/usr/bin/env python3
"""After the voice: the commas it ran over, pauses where the text has none, and long silences between sentences.

  python3 check_pauses.py SENTENCES CLIPS [--schedule schedule.json] [--speed 1.1]

SENTENCES: the JSONL used for synthesis ({"key", "say"}). CLIPS: the folder of shaped clips <key>.wav (synth_takes.py
shape). Each sentence with a finding is printed with its inner punctuation marked: [--] no pause found there,
[0.08] a pause shorter than 0.2 s; [!word 0.18s@1.20s] is a pause of 0.14 s or more where the text has no mark.

Where a missing pause breaks the logic (between a condition and its conclusion, before an example, between a list and
what follows from it), split the sentence in two: the gap between sentences is the pause. Shaping cannot add a pause
the voice did not leave.

With --schedule (the film's schedule.json, see skills/film-render-check), it also lists every stretch of more than
2.5 s of film time without narration: the picture must be moving there, or the shot's tail is cut to 1.5–1.8 s.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import voicekit  # noqa: E402


def quiet_stretches(schedule: list[dict], speed: float, longer=2.5):
    spans, t = [], 0.0
    for sh in schedule:
        spans += [(t + g["start"], t + g["end"], sh["id"]) for g in sh.get("segments", [])]
        t += sh["dur"]
    return [(b0 / speed, (a1 - b0) / speed, s0, s1)
            for (a0, b0, s0), (a1, b1, s1) in zip(spans, spans[1:]) if (a1 - b0) / speed > longer]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("sentences")
    ap.add_argument("clips")
    ap.add_argument("--schedule")
    ap.add_argument("--speed", type=float, default=1.1, help="film speed-up applied after assembly")
    a = ap.parse_args(argv)
    clips, missing, word = Path(a.clips), 0, 0
    for line in Path(a.sentences).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        f = clips / f"{r['key']}.wav"
        if not f.exists():
            continue
        marked, miss, bad = voicekit.comma_report(f, r["say"])
        if "[" in marked or bad:
            extra = "   " + " ".join(f"[!word {L:.2f}s@{at:.2f}s]" for at, L in bad) if bad else ""
            print(f"{r['key']:10} {marked}{extra}")
        missing += miss
        word += len(bad)
    print(f"{missing} punctuation marks without a pause, {word} pauses of 0.14 s or more away from punctuation")
    if a.schedule:
        rows = quiet_stretches(json.loads(Path(a.schedule).read_text(encoding="utf-8")), a.speed)
        print(f"stretches over 2.5 s of film without narration: {len(rows)}")
        for at, length, s0, s1 in rows:
            print(f"  {at:7.1f} s  {length:4.1f} s  {s0} -> {s1}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
