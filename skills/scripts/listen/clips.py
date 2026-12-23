#!/usr/bin/env python3
"""Sound clips of a film's sentences for the two recognisers (16 kHz mono Opus, plus OUT/index.jsonl).

  python3 clips.py takes SENTENCES CACHE OUT [--speed 1.1] [key-or-prefix …]
        every take of every sentence, played at film speed (before the film is made)
  python3 clips.py film FILM.mp4 SCHEDULE SENTENCES OUT [--speed 1.1] [--cover 0.2] [key-or-prefix …]
        each sentence as it sounds in the finished film

index.jsonl rows: file, key, take, in_use, pause (the take's pause score; 0 for the film), say. `takes` stops when a
recording was made from another text than the sentence's current one (see synth_takes.py verify).
A schedule segment's key is its "key" field, or <shot id>_<index in the shot>.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _env import ffmpeg  # noqa: E402
import synth_takes as st  # noqa: E402


def wanted(key: str, only) -> bool:
    return not only or any(key == p or key.startswith(p + "_") for p in only)


def take_jobs(a):
    import voicekit

    cache = Path(a.cache)
    log = st.load(cache / "takes.json", {})
    pins = st.load(cache / "pins.json", {})
    wrong = 0
    for r in st.read_sentences(a.sentences):
        if not wanted(r["key"], a.only):
            continue
        name = st.name_of(cache, r["key"], r["say"])
        use = pins.get(name) or log.get(r["key"], {}).get("pick")
        for f in st.takes_of(cache, name):
            if not st.says(f, r["say"]):
                print(f"{f.name}: recorded from another text")
                wrong += 1
                continue
            row = {"file": f"{f.stem}.opus", "key": r["key"], "take": f.name, "in_use": f.name == use,
                   "pause": voicekit.score_take(f, r["say"])["score"], "say": r["say"]}
            yield row, ["-i", str(f), "-af", f"atempo={a.speed}"]
    if wrong:
        raise SystemExit(f"{wrong} recordings do not belong to the script: synthesise them again")


def film_jobs(a):
    say = {r["key"]: r["say"] for r in st.read_sentences(a.sentences)}
    t = 0.0
    for sh in json.loads(Path(a.schedule).read_text(encoding="utf-8")):
        for i, g in enumerate(sh.get("segments", [])):
            key = g.get("key") or f"{sh['id']}_{i}"
            if wanted(key, a.only) and key in say:
                s, e = (a.cover + (t + g[k]) / a.speed for k in ("start", "end"))
                row = {"file": f"{key}.opus", "key": key, "take": "film", "in_use": True, "pause": 0, "say": say[key]}
                yield row, ["-ss", f"{max(0.0, s - 0.12):.3f}", "-t", f"{e - s + 0.24:.3f}", "-i", a.film, "-vn"]
        t += sh["dur"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    p = sub.add_parser("takes"); p.add_argument("sentences"); p.add_argument("cache"); p.add_argument("out")
    p.add_argument("--speed", type=float, default=1.1); p.add_argument("only", nargs="*")
    p = sub.add_parser("film"); p.add_argument("film"); p.add_argument("schedule"); p.add_argument("sentences")
    p.add_argument("out"); p.add_argument("--speed", type=float, default=1.1); p.add_argument("--cover", type=float, default=0.0)
    p.add_argument("only", nargs="*")
    a = ap.parse_args(argv)
    jobs = list(take_jobs(a) if a.mode == "takes" else film_jobs(a))
    out, ff = Path(a.out), ffmpeg()
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)

    def cut(job):
        subprocess.run([ff, "-v", "error", "-y", *job[1], "-ar", "16000", "-ac", "1", "-c:a", "libopus", "-b:a", "24k",
                        str(out / job[0]["file"])], check=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(cut, jobs))
    (out / "index.jsonl").write_text("".join(json.dumps(j[0], ensure_ascii=False) + "\n" for j in jobs), encoding="utf-8")
    print(f"{len(jobs)} clips of {len({j[0]['key'] for j in jobs})} sentences -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
