"""Shared pieces for checking and shaping synthesized narration (Chinese, one sentence per clip).

- syllables(text), zh_number(n): rough spoken length of a sentence.
- analyse(wav, text): inner silences of a clip, each matched to a punctuation mark of the text or not.
- score_take(wav, text): how badly a recording pauses (lower is better), used to pick one of several takes.
- shape(raw, out, text, timing): a copy with pauses brought into fixed ranges and the ends trimmed.

numpy is needed for the audio functions (imported when they run); the text functions need only the standard library.
The audio is 16-bit PCM WAV, mono or stereo.
"""
from __future__ import annotations

import re
import wave
from dataclasses import dataclass
from pathlib import Path

INNER_PUNCT = "，、；：！？,;:!?"
STOPS = "。！？；!?;"
DIGITS = "零一二三四五六七八九"


@dataclass
class Timing:
    """Pause targets in seconds. The defaults are the three-level timing the explainer films settled on."""

    pause_word: float = 0.12              # a pause away from punctuation is cut to this
    pause_punct: tuple = (0.25, 0.35)     # a clear pause at a comma is brought into this range
    pause_stop: tuple = (0.45, 0.55)      # a clear pause at a full stop inside a clip
    edge: float = 0.08                    # silence kept at either end of a clip
    clear: float = 0.14                   # only a pause at least this long is lengthened


def zh_number(v: int) -> str:
    """A whole number as read in Chinese (for counting syllables; write the voice text yourself)."""
    if v < 10:
        return DIGITS[v]
    if v < 20:
        return "十" + (DIGITS[v % 10] if v % 10 else "")
    out, zero = "", False
    for u, name in ((10000, "万"), (1000, "千"), (100, "百"), (10, "十")):
        q, v = divmod(v, u)
        if q:
            out += ("零" if zero else "") + (zh_number(q) if u == 10000 else DIGITS[q]) + name
            zero = False
        elif out:
            zero = True
    if v:
        out += ("零" if zero else "") + DIGITS[v]
    return out


def syllables(text: str) -> int:
    """Spoken syllables: a CJK character is one, a number as read in Chinese, a Latin word by its vowel groups."""
    n = 0
    for tok in re.findall(r"[一-鿿]|\d+|[A-Za-z]+", text):
        if tok.isdigit():
            n += len(zh_number(int(tok)))
        elif tok.isascii():
            n += max(1, len(re.findall(r"[aeiouy]+", tok.lower())))
        else:
            n += 1
    return n


def text_punct(text: str) -> int:
    """Inner punctuation marks (not the closing one)."""
    return sum(1 for ch in text.rstrip("。.！!？? ") if ch in INNER_PUNCT)


def read_wav(path):
    import numpy as np

    with wave.open(str(path)) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, w.getnchannels())
    return x, sr


def write_wav(path, x, sr):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(x.tobytes())


def wav_dur(path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def _loud(x, sr, rel=0.10, hop_s=0.01):
    import numpy as np

    hop = int(sr * hop_s)
    rms = np.array([np.sqrt(np.mean(x[i:i + hop].astype(np.float64) ** 2)) for i in range(0, len(x), hop)])
    return rms > max(60.0, rel * np.percentile(rms, 95)) if len(rms) else rms.astype(bool)


def gaps(x, sr, min_len=0.05):
    """Inner silences (start, end) in seconds: runs below 10 % of the loud level between the first and last sound."""
    import numpy as np

    loud = _loud(x, sr)
    idx = np.flatnonzero(loud)
    if not len(idx):
        return [], 0.0, 0.0
    out, k = [], idx[0]
    while k <= idx[-1]:
        if not loud[k]:
            j = k
            while not loud[j]:
                j += 1
            if (j - k) * 0.01 >= min_len - 1e-9:
                out.append((k * 0.01, j * 0.01))
            k = j
        k += 1
    return out, idx[0] * 0.01, (idx[-1] + 1) * 0.01


def analyse(path, text, stops=False):
    """Samples, rate, inner gaps as (start, end, kind) and the voiced time.

    Each inner punctuation mark is placed by its share of the syllables; marks and gaps are matched in order by a
    monotone alignment in which a longer gap is the likelier pause. A matched gap of at least 0.06 s is "punct" (or
    "stop" for a full stop when `stops`), any other gap "word"."""
    x, sr = read_wav(path)
    found, t0, t1 = gaps(x, sr)
    if t1 <= t0:
        return x, sr, [], 0.0
    voiced = (t1 - t0) - sum(b - a for a, b in found)
    body = text.rstrip("。.！!？? ")
    total = max(1, syllables(body))
    inner = INNER_PUNCT + ("。" if stops else "")
    mch = [ch for ch in body if ch in inner]
    marks = [syllables(body[:i]) / total * voiced for i, ch in enumerate(body) if ch in inner]
    at, before, prev = [], 0.0, t0
    for a, b in found:
        before += a - prev
        at.append(before)
        prev = b
    tol = max(0.32, 0.05 * voiced)

    def cost(m, g):
        return abs(at[g] - marks[m]) - 3 * min(0.3, found[g][1] - found[g][0])

    def ok(m, g):
        return abs(at[g] - marks[m]) <= tol and (found[g][1] - found[g][0]) >= 0.06

    M, G, INF = len(marks), len(found), float("inf")
    D = [[INF] * (G + 1) for _ in range(M + 1)]
    D[0] = [0.0] * (G + 1)
    for m in range(1, M + 1):
        D[m][0] = D[m - 1][0] + tol
        for g in range(1, G + 1):
            best = min(D[m][g - 1], D[m - 1][g] + tol)
            if ok(m - 1, g - 1):
                best = min(best, D[m - 1][g - 1] + cost(m - 1, g - 1))
            D[m][g] = best
    punct, m, g = {}, M, G
    while m > 0 and g > 0:
        if ok(m - 1, g - 1) and abs(D[m][g] - (D[m - 1][g - 1] + cost(m - 1, g - 1))) < 1e-9:
            punct[g - 1] = m - 1
            m -= 1
            g -= 1
        elif abs(D[m][g] - D[m][g - 1]) < 1e-9:
            g -= 1
        else:
            m -= 1
    pauses = [(a, b, "word" if k not in punct else "stop" if stops and mch[punct[k]] in STOPS else "punct")
              for k, (a, b) in enumerate(found)]
    return x, sr, pauses, voiced


def score_take(path, text, pause_word=0.12):
    """Seconds of pausing away from punctuation beyond `pause_word`, plus 0.1 per inner mark without a clear pause,
    plus 100 when the pace is far off (a dropped or repeated phrase). Lower is better."""
    _, _, pauses, voiced = analyse(path, text)
    word = [b - a for a, b, kind in pauses if kind == "word"]
    missing = text_punct(text) - sum(1 for a, b, kind in pauses if kind == "punct" and b - a >= 0.14)
    pace = voiced / max(1, syllables(text))
    score = sum(max(0.0, L - pause_word) for L in word) + 0.1 * max(0, missing) + (0 if 0.12 <= pace <= 0.40 else 100)
    return {"take": Path(path).name, "score": round(score, 3), "word_pauses": [round(L, 2) for L in word],
            "punct_missing": max(0, missing), "sec_per_syllable": round(pace, 3)}


def shape(raw, out, text, timing: Timing | None = None):
    """Write a copy of `raw` with pauses away from punctuation cut to pause_word, clear pauses at punctuation brought
    into their range, and the silence at either end cut to `edge`. A short dip (under `clear`) at a comma is left as it
    is: padding it would split a term where the syllable estimate put the comma wrongly."""
    import numpy as np

    t = timing or Timing()
    x, sr, pauses, _ = analyse(raw, text, stops=True)
    parts, a = [], 0
    for s0, s1, kind in pauses:
        L = s1 - s0
        if kind == "word":
            want = min(L, t.pause_word)
        else:
            lo, hi = t.pause_stop if kind == "stop" else t.pause_punct
            want = min(max(L, lo), hi) if L >= t.clear else L
        mid = int((s0 + s1) / 2 * sr)
        if want < L:
            cut = int((L - want) * sr)
            parts.append(x[a:mid - cut // 2])
            a = mid - cut // 2 + cut
        elif want > L:
            parts += [x[a:mid], np.zeros((int((want - L) * sr), x.shape[1]), dtype=np.int16)]
            a = mid
    parts.append(x[a:])
    y = np.concatenate(parts)
    loud = _loud(y, sr, rel=0.05)
    idx = np.flatnonzero(loud)
    hop = int(sr * 0.01)
    if len(idx) and t.edge is not None:
        y = y[max(0, idx[0] * hop - int(sr * t.edge)):min(len(y), (idx[-1] + 1) * hop + int(sr * t.edge))]
    write_wav(out, y, sr)
    return len(y) / sr


def comma_report(path, text):
    """The text with each inner punctuation mark followed by [--] (no pause found) or [0.08] (a pause under 0.2 s),
    and a list of pauses of 0.14 s or more where the text has no punctuation. Returns (line, missing, word_pauses)."""
    x, sr = read_wav(path)
    found, t0, t1 = gaps(x, sr)
    if t1 <= t0:
        return text, 0, []
    voiced = (t1 - t0) - sum(b - a for a, b in found)
    body = text.rstrip("。.！!？? ；;：:，,")
    total = max(1, syllables(body))
    pos = [i for i, ch in enumerate(body) if ch in INNER_PUNCT]
    marks = [syllables(body[:i]) / total * voiced for i in pos]
    at, before, prev = [], 0.0, t0
    for a, b in found:
        before += a - prev
        at.append(before)
        prev = b
    tol = max(0.5, 0.06 * voiced)
    lengths, g0 = [], 0
    for t in marks:
        cand = [g for g in range(g0, len(found)) if abs(at[g] - t) <= tol and found[g][1] - found[g][0] >= 0.06]
        if cand:
            g = max(cand, key=lambda g: (found[g][1] - found[g][0]) - 0.3 * abs(at[g] - t))
            lengths.append(found[g][1] - found[g][0])
            g0 = g + 1
        else:
            lengths.append(None)
    _, _, pauses, _ = analyse(path, text, stops=True)
    word = [(round(a, 2), round(b - a, 2)) for a, b, kind in pauses if kind == "word" and (b - a) >= 0.14]
    line, last = "", 0
    for i, L in zip(pos, lengths):
        line += body[last:i + 1] + ("[--]" if L is None else f"[{L:.2f}]" if L < 0.2 else "")
        last = i + 1
    line += body[last:]
    return line, sum(L is None for L in lengths), word
