"""Compare what the two recognisers heard with the text sent to the voice. Needs pypinyin (runs on the server).

  python rank.py CLIPS_DIR whisper.jsonl paraformer.jsonl      -> CLIPS_DIR/rank.jsonl, CLIPS_DIR/picks.json, a list on stdout

The comparison is on toneless syllables and letters, so homophones count as equal and a slip in the tone alone is invisible.
For each recording:
  misread    = spots where both heard another word; only these are worth acting on
  bad_pauses = acoustic silences (>= 0.16 s) that land inside a clause/term where the script has no punctuation (e.g. 算术张量 [0.25s] 几何)
  accent     = spots where both heard the accent only (s/sh, z/zh, c/ch, n/ng) or a letter's name
  one        = spots where one of the two heard something else (usually the recogniser)
picks.json lists the sentences whose recording in use is misread or has a bad pause and that have a better take:
`python3 synth_takes.py pin CACHE picks.json` before the film is made, or replace those sentences in a finished film.
LETTER holds how the recognisers write a letter's name read in Chinese; add the letters your films say aloud."""
import json, pathlib, re, sys
from difflib import SequenceMatcher
from pypinyin import lazy_pinyin

D = "零一二三四五六七八九"
NUM = re.compile(r"\d+(?:,\d{3})+|\d+\.\d+|\d+")
FIX = {"〇": "零", "兩": "二", "两": "二", "幺": "一"}
PUNCT = set("，、；：！？。,:;!?—…")
BAD_PAUSE_MIN = 0.16
# how the recognisers write a letter's name read in Chinese
LETTER = {"r h o": "rou ruo rouo luo ou o lo ruoou ruoer woou ruou deruoou luoou ruoyou rol", "e": "yi", "d": "di d", "b": "bi", "p": "pi p", "n": "en",
          "g": "ji", "u": "you", "r": "a er o ba", "f a i": "fei feir feier faya ph fai fa y", "o": "ou", "p h i": "fa fei v fai", "ji": "g", "di": "d",
          "s": "si", "k": "kei", "x": "ekesi"}
LETTER = {k: set(v.split()) for k, v in LETTER.items()}


def value(s):
    """A whole number as it is read in Chinese."""
    n = int(s)
    if n == 0: return "零"
    def four(v):
        out, zero = "", False
        for u, name in ((1000, "千"), (100, "百"), (10, "十"), (1, "")):
            d, v = divmod(v, u)
            if d: out += ("零" if zero and out else "") + D[d] + name; zero = False
            else: zero = True
        return out
    parts = []
    for unit in ("", "万", "亿", "万亿", "亿亿"):
        if not n: break
        n, r = divmod(n, 10000)
        if r: parts.append(("零" if r < 1000 and n else "") + four(r) + unit)
    s = "".join(reversed(parts))
    return s[1:] if s.startswith("一十") else s


def spell(tok, mode):
    if "." in tok:
        a, b = tok.split(".", 1)
        return (value(a) if a else "零") + "点" + "".join(D[int(c)] for c in b)
    return value(tok) if mode == "value" else "".join(D[int(c)] for c in tok)


def toks(s):
    out = []
    for piece in re.findall(r"[一-鿿]+|[A-Za-z]+|[φΦ]", "".join(FIX.get(c, c) for c in s)):
        out += lazy_pinyin(piece) if re.match(r"[一-鿿]", piece) else ["fai"] if piece in "φΦ" else list(piece.lower())
    return out


def best(heard, want):
    """The tokens heard; an Arabic number is read as a value or digit by digit, whichever fits the text better."""
    s = heard.replace("%", "百分之").replace("＝", "=").replace("=", "等于").replace("+", "加").replace("²", "平方")
    for m in reversed(list(NUM.finditer(s))):
        cand = [s[:m.start()] + spell(m[0].replace(",", ""), k) + s[m.end():] for k in ("value", "digits")]
        s = max(cand, key=lambda c: SequenceMatcher(None, toks(NUM.sub("", c)), want, autojunk=False).ratio())
    return toks(s)


def miss(want, got):
    return {(i1, i2): got[j1:j2] for op, i1, i2, j1, j2 in SequenceMatcher(None, want, got, autojunk=False).get_opcodes() if op != "equal"}


def same(want, got):
    fold = lambda s: re.sub(r"(an|en|in)g", r"\1", s.replace("zh", "z").replace("ch", "c").replace("sh", "s"))
    return fold("".join(got)) == fold("".join(want)) or "".join(got) in LETTER.get(" ".join(want), ())


def find_bad_pauses(say, pauses):
    """Flag acoustic silences >= BAD_PAUSE_MIN that fall where the ground-truth script `say` has no punctuation."""
    if not pauses:
        return []
    # Map each non-punctuation character of `say` to its index in `say`, and keep its lowercase/pinyin form.
    chars = [(idx, ch) for idx, ch in enumerate(say) if ch not in PUNCT and not ch.isspace()]
    if len(chars) < 2:
        return []
    say_py = [lazy_pinyin(ch)[0] if re.match(r"[一-鿿]", ch) else ch.lower() for _, ch in chars]
    bad = []
    for p in pauses:
        dur = float(p.get("dur", 0.0))
        if dur < BAD_PAUSE_MIN:
            continue
        b_clean = "".join(ch for ch in p.get("before", "") if ch not in PUNCT and not ch.isspace())
        a_clean = "".join(ch for ch in p.get("after", "") if ch not in PUNCT and not ch.isspace())
        if not b_clean or not a_clean:
            continue
        b_py = [lazy_pinyin(ch)[0] if re.match(r"[一-鿿]", ch) else ch.lower() for ch in b_clean[-5:]]
        a_py = [lazy_pinyin(ch)[0] if re.match(r"[一-鿿]", ch) else ch.lower() for ch in a_clean[:5]]
        # Find the boundary k in `chars` (between chars[k-1] and chars[k]) best matching b_py | a_py.
        best_k, best_score = None, -1
        for k in range(1, len(chars)):
            left = say_py[max(0, k - len(b_py)):k]
            right = say_py[k:min(len(chars), k + len(a_py))]
            sc = SequenceMatcher(None, left, b_py, autojunk=False).ratio() + SequenceMatcher(None, right, a_py, autojunk=False).ratio()
            if sc > best_score:
                best_score, best_k = sc, k
        if best_k is None or best_score < 1.1:
            continue
        i0, i1 = chars[best_k - 1][0], chars[best_k][0]
        between = say[i0 + 1:i1]
        if any(ch in PUNCT for ch in between):
            continue
        ctx_l = say[max(0, i0 - 5):i0 + 1]
        ctx_r = say[i1:min(len(say), i1 + 6)]
        bad.append(f"{ctx_l} [{dur:.2f}s] {ctx_r} @{p.get('at', 0):.2f}s")
    return bad


def judge(say, w, p, pauses=()):
    want = toks(say); mw, mp = miss(want, best(w, want)), miss(want, best(p, want)); misread, accent = [], 0
    for (a1, a2), ga in mw.items():
        for (b1, b2), gb in mp.items():
            if max(a1, b1) < min(a2, b2) or (a1 == a2 and b1 <= a1 <= b2) or (b1 == b2 and a1 <= b1 <= a2):
                if same(want[a1:a2], ga) or same(want[b1:b2], gb): accent += 1; continue
                lab = f"{' '.join(want[min(a1, b1):max(a2, b2)]) or '∅'} → {''.join(ga) or '∅'} / {''.join(gb) or '∅'}"
                if not re.match(r"(su|shu|∅) → (shu|su|∅) / (shu|su|∅)$", lab): misread.append(lab)      # 素数 split by the alignment
    one = sum(1 for m in (mw, mp) for (a, b), g in m.items() if not same(want[a:b], g))
    return {"misread": misread, "bad_pauses": find_bad_pauses(say, pauses), "accent": accent, "one": one}


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1])
    w_rows = {r["file"]: r for r in map(json.loads, open(sys.argv[2], encoding="utf-8"))}
    hp = {r["file"]: r["heard"] for r in map(json.loads, open(sys.argv[3], encoding="utf-8"))}
    by = {}
    for i in map(json.loads, open(folder / "index.jsonl", encoding="utf-8")):
        wr = w_rows[i["file"]]
        r = {**i, **judge(i["say"], wr["heard"], hp[i["file"]], wr.get("pauses", ())), "whisper": wr["heard"], "paraformer": hp[i["file"]]}
        by.setdefault(i["key"], []).append(r)
    bad = lambda r: 3 * len(r["misread"]) + 3 * len(r["bad_pauses"]) + r["accent"]
    picks, n_mis, n_bp = {}, 0, 0
    for key, rows in by.items():
        use = next((r for r in rows if r["in_use"]), rows[0])
        top = min(rows, key=lambda r: (bad(r) + 0.5 * r["one"], r["pause"]))
        if not use["misread"] and not use["bad_pauses"]: continue
        if use["misread"]: n_mis += 1
        if use["bad_pauses"]: n_bp += 1
        better = top is not use and bad(top) < bad(use) and top["pause"] < 90 and top["one"] <= use["one"] + 1
        if better: picks[key] = top["take"]
        issues = []
        if use["misread"]: issues.append("misread: " + "; ".join(use["misread"]))
        if use["bad_pauses"]: issues.append("bad_pause: " + "; ".join(use["bad_pauses"]))
        print(f"{key}  {use['take']}  {' | '.join(issues)}" + (f"  => {top['take']}" if better else "  (no better recording)" if len(rows) > 1 else ""))
        print(f"    text        {use['say']}\n    whisper     {use['whisper']}\n    paraformer  {use['paraformer']}")
    (folder / "rank.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for rows in by.values() for r in rows), encoding="utf-8")
    (folder / "picks.json").write_text(json.dumps(picks, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(by)} sentences: {n_mis} misread, {n_bp} bad_pause, {len(picks)} of them have a better recording")
