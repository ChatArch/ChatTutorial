#!/usr/bin/env python3
"""Several recordings ("takes") of every narration sentence, cached by text, and the choice among them.

  python3 synth_takes.py synth    SENTENCES CACHE [--takes 3] [--parallel 1] [--list]
  python3 synth_takes.py verify   SENTENCES CACHE           every recording says its sentence's current text
  python3 synth_takes.py pick     SENTENCES CACHE           score the takes, choose one per sentence -> CACHE/takes.json
  python3 synth_takes.py pin      CACHE picks.json          a choice made later (listen/rank.py) wins over the score
  python3 synth_takes.py shape    SENTENCES CACHE OUT       the chosen take, pauses shaped, 48 kHz mono -> OUT/<key>.wav
  python3 synth_takes.py estimate SENTENCES [--rate 4.8]    durations from the text alone, to lay out the picture first

SENTENCES is a JSONL file, one sentence a line: {"key": "1-2_0", "say": "送合成的文字"} (keys are file-name safe;
"say" is the voice text, already rewritten for numbers and polyphones). CACHE is a folder outside the repository.

The voice: FILM_TTS_CMD, a command template run once per take, without a shell. Placeholders: {text} (the voice text),
{text_file} (a UTF-8 file holding it) and {out} (the WAV to write). Example:
  FILM_TTS_CMD='my-tts --voice my-voice --text-file {text_file} --output {out}'
A failed call is retried twice after FILM_TTS_RETRY_WAIT seconds (default 30; a busy service answers 429).
Keep FILM_TTS_PARALLEL (or --parallel) at what the service allows: a single-model service fails calls made together.

Cache rules (each one paid for once):
- A take is CACHE/<name>_t<n>.wav with CACHE/<name>_t<n>.wav.json = {"text_sha256": ...}. <name> is the key, or the key
  plus a short hash when the key's text has changed (texts.json keeps the text behind each key), so an old recording
  is never used for new words. A file whose note names another text is moved to CACHE/../before/ and recorded again.
- Nothing already recorded is requested again.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _env import ffmpeg, need  # noqa: E402


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def read_sentences(path) -> list[dict]:
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in rows:
        if not r.get("key") or "say" not in r or "/" in r["key"]:
            raise SystemExit(f"bad sentence row: {r}")
    return rows


def load(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(path: Path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def name_of(cache: Path, key: str, text: str, texts: dict | None = None) -> str:
    """The file name of a sentence's takes: the key, or key + short hash when the key once had another text."""
    texts = load(cache / "texts.json", {}) if texts is None else texts
    return key if texts.get(key, text) == text else f"{key}_{hashlib.sha1(text.encode()).hexdigest()[:8]}"


def says(wav: Path, text: str) -> bool:
    note = wav.with_name(wav.name + ".json")
    try:
        return json.loads(note.read_text())["text_sha256"] == sha(text)
    except (OSError, KeyError, ValueError):
        return False


def takes_of(cache: Path, name: str) -> list[Path]:
    return sorted(cache.glob(f"{name}_t*.wav"), key=lambda p: p.name)


def synth_one(text: str, out: Path, template: str, wait: float):
    if out.exists() and says(out, text):
        return "cached"
    if out.exists():
        old = out.parent.parent / "before"
        old.mkdir(exist_ok=True)
        for f in (out, out.with_name(out.name + ".json")):
            if f.exists():
                f.replace(old / f.name)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tf:
        tf.write(text)
        text_file = tf.name
    try:
        args = [p.replace("{text}", text).replace("{text_file}", text_file).replace("{out}", str(out))
                for p in shlex.split(template)]
        for attempt in range(3):
            r = subprocess.run(args, stdout=subprocess.DEVNULL)
            if r.returncode == 0 and out.exists() and out.stat().st_size > 44:
                out.with_name(out.name + ".json").write_text(json.dumps({"text_sha256": sha(text)}))
                return "recorded"
            out.unlink(missing_ok=True)
            if attempt < 2:
                time.sleep(wait)
        raise RuntimeError(f"voice failed for {out.name}")
    finally:
        os.unlink(text_file)


def cmd_synth(a):
    cache = Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)
    rows = read_sentences(a.sentences)
    texts = load(cache / "texts.json", {})
    jobs = []
    for r in rows:
        name = name_of(cache, r["key"], r["say"], texts)
        texts.setdefault(name, r["say"])
        for n in range(1, a.takes + 1):
            out = cache / f"{name}_t{n}.wav"
            if not (out.exists() and says(out, r["say"])):
                jobs.append((r["say"], out))
    if a.list:
        for text, out in jobs:
            print(out.name, text)
        print(f"{len(jobs)} takes to record", file=sys.stderr)
        return 0
    save(cache / "texts.json", texts)
    template = need("FILM_TTS_CMD", "a voice command template with {text_file} or {text} and {out}")
    wait = float(os.environ.get("FILM_TTS_RETRY_WAIT", "30"))
    done = 0
    with ThreadPoolExecutor(max(1, a.parallel)) as ex:
        for _ in ex.map(lambda j: synth_one(j[0], j[1], template, wait), jobs):
            done += 1
            if done % 10 == 0:
                print(f"{done} / {len(jobs)}", flush=True)
    print(f"recorded {len(jobs)} takes")
    return 0


def cmd_verify(a):
    cache, wrong, missing = Path(a.cache), 0, 0
    for r in read_sentences(a.sentences):
        name = name_of(cache, r["key"], r["say"])
        files = takes_of(cache, name)
        if not files:
            missing += 1
            print(f"{r['key']}: no recording")
        for f in files:
            if not says(f, r["say"]):
                wrong += 1
                print(f"{f.name}: recorded from another text")
    print(f"{wrong} recordings of another text, {missing} sentences without a recording")
    return 1 if wrong or missing else 0


def cmd_pick(a):
    import voicekit

    cache = Path(a.cache)
    pins = load(cache / "pins.json", {})
    log = {}
    for r in read_sentences(a.sentences):
        name = name_of(cache, r["key"], r["say"])
        files = [f for f in takes_of(cache, name) if says(f, r["say"])]
        if not files:
            print(f"{r['key']}: no recording of this text")
            continue
        rows = [voicekit.score_take(f, r["say"], a.pause_word) for f in files]
        pick = min(rows, key=lambda x: x["score"])["take"]
        pin = pins.get(name)
        if pin and (cache / pin).exists() and says(cache / pin, r["say"]):
            pick = pin
        log[r["key"]] = {"name": name, "text": r["say"], "pick": pick, "pinned": pick == pin, "takes": rows}
        flag = " (pinned)" if pick == pin else ""
        print(f"{r['key']:10} {pick}{flag}  " + "  ".join(f"{x['take'].rsplit('_', 1)[-1]}={x['score']}" for x in rows))
    save(cache / "takes.json", log)
    return 0


def cmd_pin(a):
    cache = Path(a.cache)
    pins = load(cache / "pins.json", {})
    new = json.loads(Path(a.picks).read_text(encoding="utf-8"))
    for key, take in new.items():
        pins[take.rsplit("_t", 1)[0]] = take
    save(cache / "pins.json", pins)
    print(f"{len(new)} pins written, {len(pins)} in all -> {cache / 'pins.json'}")
    return 0


def cmd_shape(a):
    import voicekit

    cache, out = Path(a.cache), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    log = load(cache / "takes.json", {})
    timing = voicekit.Timing(pause_word=a.pause_word, pause_punct=(a.punct_lo, a.punct_hi),
                             pause_stop=(a.stop_lo, a.stop_hi), edge=a.edge)
    durs, ff = {}, ffmpeg()
    for r in read_sentences(a.sentences):
        entry = log.get(r["key"])
        if not entry or entry["text"] != r["say"]:
            raise SystemExit(f"{r['key']}: run `pick` first (no choice for the current text)")
        tmp = out / f"{r['key']}_shaped.wav"
        voicekit.shape(cache / entry["pick"], tmp, r["say"], timing)
        dst = out / f"{r['key']}.wav"
        af = ["-af", f"atempo={a.tempo:.4f}"] if abs(a.tempo - 1) > 1e-3 else []
        subprocess.run([ff, "-loglevel", "error", "-y", "-i", str(tmp), *af, "-ar", "48000", "-ac", "1", str(dst)], check=True)
        tmp.unlink()
        durs[r["key"]] = round(voicekit.wav_dur(dst), 3)
    save(out / "durations.json", durs)
    print(f"{len(durs)} clips, {sum(durs.values()):.1f} s of speech -> {out}")
    return 0


def cmd_estimate(a):
    import voicekit

    durs = {r["key"]: round(voicekit.syllables(r["say"]) / a.rate, 3) for r in read_sentences(a.sentences)}
    print(json.dumps(durs, ensure_ascii=False, indent=1))
    print(f"{sum(durs.values()):.1f} s of speech at {a.rate} syllables a second (an estimate)", file=sys.stderr)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("synth"); p.add_argument("sentences"); p.add_argument("cache")
    p.add_argument("--takes", type=int, default=3)
    p.add_argument("--parallel", type=int, default=int(os.environ.get("FILM_TTS_PARALLEL", "1")))
    p.add_argument("--list", action="store_true", help="only list what would be recorded")
    p = sub.add_parser("verify"); p.add_argument("sentences"); p.add_argument("cache")
    p = sub.add_parser("pick"); p.add_argument("sentences"); p.add_argument("cache")
    p.add_argument("--pause-word", type=float, default=0.12)
    p = sub.add_parser("pin"); p.add_argument("cache"); p.add_argument("picks")
    p = sub.add_parser("shape"); p.add_argument("sentences"); p.add_argument("cache"); p.add_argument("out")
    p.add_argument("--pause-word", type=float, default=0.12)
    p.add_argument("--punct-lo", type=float, default=0.25); p.add_argument("--punct-hi", type=float, default=0.35)
    p.add_argument("--stop-lo", type=float, default=0.45); p.add_argument("--stop-hi", type=float, default=0.55)
    p.add_argument("--edge", type=float, default=0.08)
    p.add_argument("--tempo", type=float, default=1.0, help="speed the clip up (atempo), at most about 1.06")
    p = sub.add_parser("estimate"); p.add_argument("sentences")
    p.add_argument("--rate", type=float, default=4.8, help="syllables a second of the voice after shaping")
    a = ap.parse_args(argv)
    return {"synth": cmd_synth, "verify": cmd_verify, "pick": cmd_pick, "pin": cmd_pin,
            "shape": cmd_shape, "estimate": cmd_estimate}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
