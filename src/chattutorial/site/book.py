"""A book course: parts and numbered chapters, read one chapter at a time.

Layout (``kind: book`` in tutorial.yml)::

    tutorial.yml            kind: book; title, subtitle, intro (text or {zh: …, en: …}); lang; langs: [zh, en];
                            links: [{title, url, note}] shown on the course page; source: {title, url, note};
                            styles: [assets/book.css]; script: assets/book.js
    book.<lang>.yml         parts: [{id, title, label, intro, chapters: [{id, title, number, label, url}]}]
                            (book.yml for a book in one language; JSON is fine, it is YAML too)
    chapters/<lang>/<id>.html or .md
    assets/                 the course's own styles, scripts and images, served under /c/<course>/assets/

A chapter with ``url`` is an entry of the contents that leads elsewhere; it has no file. Without ``number`` the
chapters are numbered 1, 2, … through the book; a book that numbers its own way (front matter without a number,
appendices A, B, …) writes ``number`` (``""`` for none) and may write ``label`` (“第 3 章”, “Appendix A”).

``.md`` chapters use the site's small Markdown. ``.html`` chapters are sent as they are, for books with their own
renderer (formulas, tables, figures); they are trusted like the rest of the course folder. A chapter links to
another one with ``#/read/<id>`` (and ``?section=<heading id>``). After a chapter is shown, the page loads the
course's ``script`` as a module and calls its ``enhance(element, {lang, course})`` if there is one.
"""

from __future__ import annotations

import html
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .library import CONFIG, DATA_DIR, ID_RE, LOCAL_CONFIG, Issue, LibraryError, _read_yaml
from .markdown import render

_HEADING = re.compile(r'<h2\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</h2>', re.S)
_TAG = re.compile(r"<[^>]+>")
_READ = re.compile(r'href="#/read/([A-Za-z0-9_-]+)')


@dataclass
class BookChapter:
    id: str
    title: str
    number: str = ""
    label: str = ""
    url: str | None = None


@dataclass
class BookPart:
    id: str
    title: str
    label: str = ""
    intro: str = ""
    chapters: list[BookChapter] = field(default_factory=list)


@dataclass
class Book:
    root: Path
    config: dict[str, Any]
    langs: list[str]
    parts: dict[str, list[BookPart]]            # by language
    issues: list[Issue]
    kind = "book"

    @property
    def lang(self) -> str:
        return self.langs[0]

    @property
    def data_dir(self) -> Path:
        return Path(self.config.get("data") or self.root / DATA_DIR)

    def language(self, lang: str | None) -> str:
        """The language to answer in: the one asked for if the book has it."""
        return lang if lang in self.langs else self.lang

    def chapters(self, lang: str) -> list[BookChapter]:
        """The chapters with a text, in reading order."""
        return [ch for part in self.parts.get(lang, []) for ch in part.chapters if not ch.url]

    def chapter_file(self, lang: str, cid: str) -> Path | None:
        for ext in (".html", ".md"):
            p = self.root / "chapters" / lang / f"{cid}{ext}"
            if p.is_file():
                return p
        return None

    def chapter_html(self, lang: str, cid: str) -> str | None:
        path = self.chapter_file(lang, cid)
        if path is None:
            return None
        source = path.read_text(encoding="utf-8")
        return render(source) if path.suffix == ".md" else source

    def asset(self, rel: str) -> Path | None:
        base = (self.root / "assets").resolve()
        target = (base / rel).resolve()
        return target if target.is_relative_to(base) and target.is_file() else None


def outline(chapter_html: str) -> list[dict[str, str]]:
    """The chapter's sections: its ``<h2 id>`` headings, as ``[{id, title}]``."""
    return [{"id": html.unescape(m.group(1)), "title": html.unescape(_TAG.sub("", m.group(2))).strip()}
            for m in _HEADING.finditer(chapter_html)]


def _book_file(root: Path, lang: str, single: bool) -> Path | None:
    names = [f"book.{lang}.yml", f"book.{lang}.json"] + (["book.yml", "book.json"] if single else [])
    return next((root / n for n in names if (root / n).is_file()), None)


def load_book(root: str | os.PathLike[str]) -> Book:
    root = Path(root).resolve()
    if not (root / CONFIG).is_file():
        raise LibraryError(f"no {CONFIG} in {root}")
    config = _read_yaml(root / CONFIG)
    if (root / LOCAL_CONFIG).is_file():
        config.update(_read_yaml(root / LOCAL_CONFIG))
    issues: list[Issue] = []
    first = "en" if config.get("lang") == "en" else "zh"
    given = config.get("langs")
    langs = list(dict.fromkeys([first, *[x for x in given if x in ("zh", "en")]])) if isinstance(given, list) else [first]
    parts: dict[str, list[BookPart]] = {}
    for lang in langs:
        path = _book_file(root, lang, len(langs) == 1)
        if path is None:
            issues.append(Issue("error", CONFIG, f"no book.{lang}.yml"))
            parts[lang] = []
            continue
        where = path.name
        data = _read_yaml(path)
        out: list[BookPart] = []
        seen: set[str] = set()
        number = 0
        for i, p in enumerate(data.get("parts") or []):
            if not isinstance(p, dict) or not p.get("title"):
                issues.append(Issue("error", where, f"part {i + 1} needs a title"))
                continue
            part = BookPart(id=str(p.get("id") or f"part-{i + 1}"), title=str(p["title"]), label=str(p.get("label") or ""),
                            intro=str(p.get("intro") or ""))
            for ch in p.get("chapters") or []:
                if not isinstance(ch, dict) or not ID_RE.match(str(ch.get("id") or "")) or not ch.get("title"):
                    issues.append(Issue("error", where, f"{part.id}: a chapter needs id and title"))
                    continue
                cid = str(ch["id"])
                if cid in seen:
                    issues.append(Issue("error", where, f"chapter {cid!r} is listed twice"))
                    continue
                seen.add(cid)
                if "number" in ch:
                    num = str(ch["number"] if ch["number"] is not None else "")
                elif ch.get("url"):
                    num = ""
                else:
                    number += 1
                    num = str(number)
                chapter = BookChapter(id=cid, title=str(ch["title"]), number=num, label=str(ch.get("label") or ""),
                                      url=str(ch["url"]) if ch.get("url") else None)
                part.chapters.append(chapter)
            out.append(part)
        parts[lang] = out
    book = Book(root=root, config=config, langs=langs, parts=parts, issues=issues)
    config["links"] = _localized_links(config.get("links"), "links", issues)
    config["nav"] = _nav(config.get("nav"), {ch.id for part in parts[first] for ch in part.chapters}, issues)
    return book


def _localized_links(items: Any, what: str, issues: list[Issue]) -> list[dict[str, Any]]:
    """A list of ``{title, url, note}`` where title and note may be ``{zh: …, en: …}``."""
    if items is None:
        return []
    if not isinstance(items, list):
        issues.append(Issue("error", CONFIG, f"{what} must be a list"))
        return []
    out = []
    for i, x in enumerate(items):
        if not isinstance(x, dict) or not x.get("url"):
            issues.append(Issue("error", CONFIG, f"{what} {i + 1} needs url"))
            continue
        out.append({"title": x.get("title") or str(x["url"]), "url": str(x["url"]), "note": x.get("note") or "",
                    "tab": x.get("tab") is True})
    return out


def _nav(items: Any, ids: set[str], issues: list[Issue]) -> list[dict[str, Any]]:
    """The course's own top bar: ``{title, chapter, section?}`` for a place in the book, ``{title, url}`` elsewhere."""
    if items is None:
        return []
    if not isinstance(items, list):
        issues.append(Issue("error", CONFIG, "nav must be a list"))
        return []
    out = []
    for i, x in enumerate(items):
        if not isinstance(x, dict) or not x.get("title") or not (x.get("chapter") or x.get("url")):
            issues.append(Issue("error", CONFIG, f"nav {i + 1} needs title and chapter or url"))
        elif x.get("chapter") and str(x["chapter"]) not in ids:
            issues.append(Issue("error", CONFIG, f"nav {i + 1}: unknown chapter {x['chapter']!r}"))
        else:
            out.append({k: x[k] for k in ("title", "chapter", "section", "url") if x.get(k)})
    return out


def check_book(book: Book) -> list[Issue]:
    """Every chapter of the contents has a file, the languages list the same chapters, links lead to chapters."""
    issues = list(book.issues)
    ids = {lang: [ch.id for part in book.parts[lang] for ch in part.chapters] for lang in book.langs}
    for lang in book.langs:
        if ids[lang] != ids[book.lang]:
            issues.append(Issue("error", f"book.{lang}.yml", f"chapters differ from book.{book.lang}.yml"))
        known = set(ids[lang])
        for ch in book.chapters(lang):
            where = f"chapters/{lang}/{ch.id}"
            text = book.chapter_html(lang, ch.id)
            if text is None:
                issues.append(Issue("error", where, "no .html or .md file"))
                continue
            for target in sorted(set(_READ.findall(text)) - known):
                issues.append(Issue("error", where, f"links to unknown chapter {target!r}"))
        folder = book.root / "chapters" / lang
        listed = {ch.id for ch in book.chapters(lang)}
        for f in sorted(folder.glob("*")) if folder.is_dir() else []:
            if f.suffix in (".html", ".md") and f.stem not in listed:
                issues.append(Issue("warning", f"chapters/{lang}/{f.name}", "not in the contents"))
    for key in ("styles", "script"):
        value = book.config.get(key) or []
        for rel in [value] if isinstance(value, str) else value:
            if not str(rel).startswith("assets/") or book.asset(str(rel)[len("assets/"):]) is None:
                issues.append(Issue("error", CONFIG, f"{key}: {rel!r} is not a file under assets/"))
    return issues
