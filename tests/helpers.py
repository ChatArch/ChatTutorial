"""A small example library with a fake video for the tests."""

import struct
from pathlib import Path

from chattutorial.site.scaffold import init

SRT = """1
00:00:00,500 --> 00:00:04,000
第一句。
First line.

2
00:00:04,000 --> 00:00:09,500
第二句，讲一个例子。
Second line.

3
00:00:10,000 --> 00:00:20,000
第三句。
Third line.
"""


def fake_mp4(path: Path, seconds: float) -> None:
    """An MP4 header with only ftyp and moov/mvhd: enough for mp4_duration, not playable."""
    mvhd_payload = b"\0" * 4 + b"\0" * 8 + struct.pack(">II", 1000, int(seconds * 1000)) + b"\0" * 80
    mvhd = struct.pack(">I4s", 8 + len(mvhd_payload), b"mvhd") + mvhd_payload
    moov = struct.pack(">I4s", 8 + len(mvhd), b"moov") + mvhd
    ftyp = struct.pack(">I4s", 16, b"ftyp") + b"isom\0\0\0\1"
    path.write_bytes(ftyp + moov + b"\0" * 64)


def make_library(root: Path, with_video: bool = True) -> Path:
    init(root)
    if with_video:
        fake_mp4(root / "media" / "welcome.mp4", 90.0)
        (root / "media" / "welcome.srt").write_text(SRT, encoding="utf-8")
        p = root / "lessons" / "welcome.md"
        p.write_text(p.read_text(encoding="utf-8").replace("status: making", "status: review"), encoding="utf-8")
    return root


def make_book(root: Path, langs: tuple[str, ...] = ("zh", "en")) -> Path:
    """A small book course: two parts, two chapters with a text and one entry that leads elsewhere."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "tutorial.yml").write_text(
        "kind: book\ntitle: {zh: 示例书, en: Sample book}\nintro: {zh: 一本小书。, en: A small book.}\n"
        f"lang: {langs[0]}\nlangs: [{', '.join(langs)}]\nstyles: [assets/book.css]\n"
        "links:\n  - {title: {zh: 原站, en: Its own site}, url: https://example.org/}\n", encoding="utf-8")
    (root / "assets").mkdir(exist_ok=True)
    (root / "assets" / "book.css").write_text(".x { color: red; }\n", encoding="utf-8")
    for lang in langs:
        zh = lang == "zh"
        (root / f"book.{lang}.yml").write_text(
            "parts:\n"
            f"  - id: front\n    title: {'前言' if zh else 'Front matter'}\n    chapters:\n"
            f"      - {{id: preface, title: {'前言' if zh else 'Preface'}, number: ''}}\n"
            f"  - id: main\n    title: {'正文' if zh else 'Text'}\n    label: {'第一部分' if zh else 'Part I'}\n    chapters:\n"
            f"      - {{id: first, title: {'第一章' if zh else 'First'}, number: '1'}}\n"
            f"      - {{id: lab, title: {'实验' if zh else 'Lab'}, number: '', url: 'https://example.org/lab'}}\n", encoding="utf-8")
        folder = root / "chapters" / lang
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "preface.md").write_text(("# 前言\n\n先读[第一章](#/read/first)。\n" if zh else "# Preface\n\nRead [the first chapter](#/read/first).\n"), encoding="utf-8")
        (folder / "first.html").write_text('<h1>x</h1>\n<h2 id="s-a">' + ("甲" if zh else "A") + '</h2>\n<p><a href="#/read/preface?section=s">back</a></p>\n'
                                           '<h2 id="s-b">B &amp; C</h2>\n', encoding="utf-8")
    return root


def make_site(root: Path) -> Path:
    """A site of two courses: the example library in the site folder itself and a book in courses/book."""
    make_library(root)
    make_book(root / "courses" / "book")
    (root / "site.yml").write_text(
        "title: {zh: 教材, en: Textbooks}\ngithub: https://github.com/example/site\nlang: zh\nlangs: [zh, en]\ndefault: films\n"
        "courses:\n  - {id: films, path: .}\n  - {id: book, path: courses/book}\n"
        "sections:\n  - {title: {zh: 怎么用, en: How to use}, text: {zh: 选一门课。, en: Pick a course.}}\n"
        "sites:\n  - {title: 知识库, url: 'https://example.org/kb', label: {zh: 知识库, en: Knowledge base}, cover: kb.png}\n"
        "updates:\n  - {date: 2026-01-02, text: {zh: 加了一本书。, en: A book was added.}}\n"
        "resources:\n  - {title: 配套站, url: 'https://example.org/', note: {zh: 图解, en: Diagrams}}\n", encoding="utf-8")
    return root
