"""The film scripts in skills/scripts: the parts that need only the standard library (no ffmpeg, no numpy)."""

import json
import os
import struct
import subprocess
import sys
import wave
from pathlib import Path

import pytest

os.environ.setdefault("FILM_ENV", str(Path(__file__).with_name("no-such-film.env")))
SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import _env  # noqa: E402
import captions  # noqa: E402
import check_film  # noqa: E402
import polyphones  # noqa: E402
import repo_snapshot  # noqa: E402
import synth_takes  # noqa: E402
import voicekit  # noqa: E402


def test_env_file_fills_only_missing_values(tmp_path, monkeypatch):
    env = tmp_path / "film.env"
    env.write_text("# machine values\nexport A_FILM_X=/opt/x   # a comment\nA_FILM_CMD='tts --text-file {text_file} --out {out}'\nA_FILM_SET=file\n")
    monkeypatch.setenv("FILM_ENV", str(env))
    monkeypatch.setenv("A_FILM_SET", "env")
    monkeypatch.delenv("A_FILM_X", raising=False)
    monkeypatch.delenv("A_FILM_CMD", raising=False)
    assert _env.load_env_file() == env
    assert os.environ["A_FILM_X"] == "/opt/x"
    assert os.environ["A_FILM_CMD"] == "tts --text-file {text_file} --out {out}"
    assert os.environ["A_FILM_SET"] == "env"


def test_numbers_and_syllables():
    assert voicekit.zh_number(29321) == "二万九千三百二十一"
    assert voicekit.zh_number(105) == "一百零五"
    assert voicekit.zh_number(12) == "十二"
    assert voicekit.syllables("取 N 等于 15") == 1 + 1 + 2 + 2
    assert voicekit.text_punct("最大公约数，是一就接着走。") == 1


def test_polyphones_lexicon_and_rules():
    assert polyphones.apply("圈长和步长一般地都要算") == "圈常和步常一般的都要算"
    assert polyphones.apply("一般地方") == "一般地方"            # 地方: 地 stays dì
    assert polyphones.apply("二〇〇二年的奇数") == "二零零二年的基数"
    hits = polyphones.scan([("s1", "两数的差是三，这个数得是素数")])
    assert [h[1] for h in hits] == ["差", "得"]
    assert polyphones.scan([("s1", "两数的差是三")], ok=["的差是"]) == []
    extra = polyphones.load_lexicon(None)
    assert polyphones.apply("肖尔算法", extra) == "肖尔算法"


def test_captions_roundtrip(tmp_path):
    sched = [{"id": "1-1", "dur": 4.0, "segments": [{"start": 0.35, "end": 3.0, "captions": [
        {"start": 0.35, "end": 1.6, "zh": "假设要分解的数", "en": "Say the number"},
        {"start": 1.6, "end": 3.0, "zh": "是 29321", "en": "is 29321"}]}]},
             {"id": "1-2", "dur": 2.0, "segments": [{"start": 0.3, "end": 0.6, "captions": [
                 {"start": 0.3, "end": 0.6, "zh": "这一行字幕显示的时间太短而且字数也超过了十八个", "en": ""}]}]}]
    out = tmp_path / "f.srt"
    assert captions.write_srt(sched, out, speed=1.1, cover=0.2) == 3
    cues = captions.read_srt(out)
    assert cues[0][0] == pytest.approx(0.2 + 0.35 / 1.1, abs=1e-3)
    assert cues[2][0] == pytest.approx(0.2 + 4.3 / 1.1, abs=1e-3)
    assert cues[0][2] == ["假设要分解的数", "Say the number"]
    errors, warnings = captions.check(cues, film_len=4.0)
    assert len(errors) == 1 and "after the film" in errors[0]
    assert len(warnings) == 2


def test_faststart(tmp_path):
    def atom(kind, body=b""):
        return struct.pack(">I4s", 8 + len(body), kind) + body

    good, bad = tmp_path / "good.mp4", tmp_path / "bad.mp4"
    good.write_bytes(atom(b"ftyp", b"isom") + atom(b"moov", b"x" * 20) + atom(b"mdat", b"y" * 50))
    bad.write_bytes(atom(b"ftyp", b"isom") + atom(b"mdat", b"y" * 50) + atom(b"moov", b"x" * 20))
    assert check_film.faststart(good) is True
    assert check_film.faststart(bad) is False


def test_markdown_blocks():
    md = "# 标题 *斜体*\n\n第一段\n接着写。\n\n- 一条 `code`\n\n| a | b |\n|---|---|\n| [链接](x) | <script> |\n\n```\nskip\n```\n> 引用"
    b = repo_snapshot.blocks(md)
    assert [x["k"] for x in b] == ["h1", "p", "li", "row", "row", "quote"]
    assert b[0]["html"] == "标题 <i>斜体</i>"
    assert b[1]["html"] == "第一段 接着写。"
    assert b[4]["cells"] == ["<u>链接</u>", "&lt;script>"]
    assert len(repo_snapshot.blocks(md, limit=2)) == 2


def _fake_voice(tmp_path):
    """A voice command for the test: writes 0.2 s of silence and records how often it ran."""
    script = tmp_path / "voice.py"
    script.write_text(
        "import sys, wave\n"
        "text = open(sys.argv[1], encoding='utf-8').read()\n"
        "open(sys.argv[3], 'a', encoding='utf-8').write(text + '\\n')\n"
        "w = wave.open(sys.argv[2], 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)\n"
        "w.writeframes(b'\\0\\0' * 1600); w.close()\n")
    calls = tmp_path / "calls.txt"
    return f"{sys.executable} {script} {{text_file}} {{out}} {calls}", calls


def test_takes_are_cached_by_text(tmp_path, monkeypatch):
    cmd, calls = _fake_voice(tmp_path)
    monkeypatch.setenv("FILM_TTS_CMD", cmd)
    sentences, cache = tmp_path / "s.jsonl", tmp_path / "cache"
    rows = [{"key": "1-1_0", "say": "第一句。"}, {"key": "1-1_1", "say": "第二句，带一个逗号。"}]
    sentences.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    assert synth_takes.main(["synth", str(sentences), str(cache), "--takes", "2"]) == 0
    assert len(calls.read_text(encoding="utf-8").splitlines()) == 4
    assert synth_takes.main(["verify", str(sentences), str(cache)]) == 0
    assert synth_takes.main(["synth", str(sentences), str(cache), "--takes", "2"]) == 0
    assert len(calls.read_text(encoding="utf-8").splitlines()) == 4          # nothing asked again
    rows[1]["say"] = "第二句，改过了。"
    sentences.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    assert synth_takes.main(["verify", str(sentences), str(cache)]) == 1     # the new text has no recording yet
    assert synth_takes.main(["synth", str(sentences), str(cache), "--takes", "2"]) == 0
    assert len(calls.read_text(encoding="utf-8").splitlines()) == 6
    names = sorted(p.name for p in cache.glob("1-1_1*_t*.wav"))
    assert len(names) == 4 and any(n.startswith("1-1_1_t") for n in names)  # the old takes stay, under the old name
    assert synth_takes.main(["verify", str(sentences), str(cache)]) == 0
    picks = tmp_path / "picks.json"
    picks.write_text(json.dumps({"1-1_0": "1-1_0_t2.wav"}))
    assert synth_takes.main(["pin", str(cache), str(picks)]) == 0
    assert json.loads((cache / "pins.json").read_text()) == {"1-1_0": "1-1_0_t2.wav"}
    with wave.open(str(cache / "1-1_0_t1.wav")) as w:
        assert w.getnframes() == 1600


def test_scripts_show_help():
    for name in ["polyphones.py", "synth_takes.py", "check_pauses.py", "captions.py", "loudnorm.py", "check_film.py",
                 "frame_sheet.py", "repo_snapshot.py", "site_check.py", "listen/clips.py"]:
        r = subprocess.run([sys.executable, str(SCRIPTS / name), "--help"], capture_output=True, text=True,
                           env={**os.environ, "FFMPEG": "ffmpeg"})
        assert r.returncode == 0, (name, r.stderr)
