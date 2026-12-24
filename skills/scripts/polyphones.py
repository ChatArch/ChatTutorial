#!/usr/bin/env python3
"""Polyphones the voice is likely to misread, and the shared reading lexicon.

  python3 polyphones.py --text draft.txt                    one sentence or paragraph per line (caption '|' is ignored)
  python3 polyphones.py --jsonl sentences.jsonl             {"key": ..., "say": ...} per line (the voice text)
  python3 polyphones.py --jsonl s.jsonl --lexicon my.tsv --ok accepted.txt
  python3 polyphones.py --apply --text draft.txt            print each line with the lexicon applied

A synthesized voice picks a reading by itself and gets the technical ones wrong (圈长 read zhǎng, 一般地 read dì).
The voice takes plain text, so a polyphone is fixed by writing a single-reading homophone in the voice text; the
caption keeps the written form. pypinyin makes the same mistakes as the voice, so it decides nothing here.

Lexicon: the built-in general list below, plus --lexicon FILE (lines `word<TAB>voice form`, `#` comments). Every
misreading found once goes into the lexicon so it never comes back in another film.
Accepted spots: --ok FILE, one context string per line; a hit whose context contains one is not listed (heard and
read right). Each remaining hit is fixed in the lexicon or the film's own replacements, or heard and accepted.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# context rule: character, pattern, the reading the context needs, what to write instead
RULES = [
    ("地", r"(?<![土天大场境基园各本外当此余目陆草田墓高低山盆平耕湿腹见质])地(?![方区图址球面上下点位带震铁毯道盘形理质板势域壳主产])",
     "de", "的"),
    ("长", r"(?<=[圈尾步周边码字波链全路期])长", "cháng", "常"),
    ("差", r"(?<=[的作求做])差|差(?=[是跟与和为等])", "chā", "插 / 两数之差"),
    ("得", r"(?<![觉记获取赢懂值晓显难免见舍使])得(?=[是要先再有])", "děi", "rewrite: 必须是 / 要"),
    ("数", r"数(?=一数|一下|出来|到|数)", "shǔ", "鼠 / rewrite"),
    ("重", r"重(?=复|新|来|叠|合|做|写|算)", "chóng", "(usually right; spot-check)"),
    ("奇", r"奇(?=[数偶素合质])", "jī", "基"),
    ("〇", r"〇〇", "líng líng", "零零"),
]

# 长 = cháng in a length; 地 = de after an adverb (地方、土地 … never match: the whole word is listed)
_LENGTH = ["圈长", "尾长", "步长", "周长", "边长", "码长", "字长", "波长", "链长", "全长", "路长", "期长"]
_ADVERB_DI = ["一般地", "粗略地", "大致地", "依次地", "逐个地", "逐步地", "逐一地", "自然地", "简单地", "同样地", "相应地",
              "随机地", "均匀地", "独立地", "反复地", "不断地", "严格地", "直接地", "具体地", "大概地", "近似地", "精确地",
              "快速地", "飞快地", "慢慢地", "轻易地", "有效地", "高效地", "平均地", "公平地", "安全地", "正确地", "错误地"]
_NOT_NOUN = "(?![方区图址球面上下点位带震铁毯道盘形理质板势域壳主产])"
LEXICON = ([(re.escape(w), w[:-1] + "常") for w in _LENGTH]
           + [(re.escape(w) + _NOT_NOUN, w[:-1] + "的") for w in _ADVERB_DI]
           + [("奇数", "基数"), ("奇偶", "基偶"), ("奇素数", "基素数"), ("〇〇", "零零")])


def load_lexicon(path: str | None) -> list[tuple[str, str]]:
    extra = []
    if path:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            word, _, voice = line.partition("\t")
            if voice:
                extra.append((re.escape(word.strip()), voice.strip()))
    return extra


def apply(text: str, extra: list[tuple[str, str]] = ()) -> str:
    """The voice text: the film's own (extra) replacements first, then the general lexicon."""
    for a, b in list(extra) + LEXICON:
        text = re.sub(a, b, text)
    return text


def scan(lines, ok=()):
    """lines: (label, voice text). Returns (label, char, reading, context, suggestion) for each rule hit whose context
    holds none of `ok`."""
    hits = []
    for label, text in lines:
        for ch, pat, reading, sug in RULES:
            for m in re.finditer(pat, text):
                ctx = text[max(0, m.start() - 6):m.start() + 5]
                if not any(o in ctx for o in ok):
                    hits.append((label, ch, reading, ctx, sug))
    return hits


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="one sentence or paragraph per line")
    src.add_argument("--jsonl", help='{"key": ..., "say": ...} per line')
    ap.add_argument("--lexicon", help="extra lexicon: word<TAB>voice form per line")
    ap.add_argument("--ok", help="accepted contexts, one per line")
    ap.add_argument("--apply", action="store_true", help="print the voice text after the lexicon instead of the hits")
    a = ap.parse_args(argv)
    extra = load_lexicon(a.lexicon)
    if a.text:
        raw = [l.strip() for l in Path(a.text).read_text(encoding="utf-8").splitlines() if l.strip()]
        lines = [(f"line {k + 1}", apply(l.replace("|", ""), extra)) for k, l in enumerate(raw)]
    else:
        rows = [json.loads(l) for l in Path(a.jsonl).read_text(encoding="utf-8").splitlines() if l.strip()]
        lines = [(r["key"], apply(r["say"].replace("|", ""), extra)) for r in rows]
    if a.apply:
        for label, text in lines:
            print(f"{label}\t{text}")
        return 0
    ok = [l.strip() for l in Path(a.ok).read_text(encoding="utf-8").splitlines() if l.strip()] if a.ok else []
    hits = scan(lines, ok)
    for label, ch, reading, ctx, sug in hits:
        print(f"{label:9} {ch} → {reading:9} …{ctx}…   write: {sug}")
    print(f"{len(hits)} spots to decide", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
