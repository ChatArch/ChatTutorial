"""A site: one course or several, each in its own folder.

The folder given to ``serve`` is the site. With a ``site.yml`` it lists the courses::

    title: Textbooks                 text, or {zh: …, en: …}
    subtitle: …
    intro: …                         Markdown, shown above the list of courses
    lang: zh                         the language the pages open in
    langs: [zh, en]                  the languages the switch offers (default: only ``lang``)
    default: films                   the course that addresses without a course belong to (default: the first)
    courses:
      - {id: films, path: .}         a folder with tutorial.yml; ``.`` is the site folder itself
      - {id: book, path: courses/book}
    login: …                         as in tutorial.yml, for the whole site
    data: …                          where the accounts are kept (default: .chattutorial in the site folder)

``site.local.yml`` (not meant for git) is merged over it. Without ``site.yml`` the folder is a library and the site
has that one course.

A course is a library of lessons (``chattutorial.site.library``) or, with ``kind: book`` in its ``tutorial.yml``,
a book (``chattutorial.site.book``). Feedback, verdicts and comments stay in each course's own data folder; the
accounts and the way to log in belong to the site.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .library import CONFIG, DATA_DIR, ID_RE, LOCAL_CONFIG, Issue, Library, LibraryError, _read_yaml, load

SITE_CONFIG = "site.yml"
SITE_LOCAL_CONFIG = "site.local.yml"
LANGS = ("zh", "en")


def text(value: Any, lang: str, fallback: str = "") -> str:
    """A text from the config: a plain string, or ``{zh: …, en: …}`` (the other language when one is missing)."""
    if isinstance(value, dict):
        for key in (lang, *LANGS):
            if value.get(key):
                return str(value[key])
        return fallback
    return str(value) if value is not None else fallback


def course_kind(root: Path) -> str:
    """``book`` or ``lessons``, from the course's tutorial.yml."""
    path = root / CONFIG
    if not path.is_file():
        raise LibraryError(f"no {CONFIG} in {root}")
    return "book" if _read_yaml(path).get("kind") == "book" else "lessons"


@dataclass
class Shelf:
    root: Path
    config: dict[str, Any]
    courses: dict[str, Path]            # id -> folder, in the order of the list
    single: bool                        # no site.yml: the folder is the one course
    issues: list[Issue] = field(default_factory=list)

    @property
    def lang(self) -> str:
        return "en" if self.config.get("lang") == "en" else "zh"

    @property
    def langs(self) -> list[str]:
        given = self.config.get("langs")
        langs = [x for x in given if x in LANGS] if isinstance(given, list) else []
        return list(dict.fromkeys([self.lang, *langs])) if langs else [self.lang]

    @property
    def default(self) -> str:
        d = self.config.get("default")
        return str(d) if d in self.courses else next(iter(self.courses))

    @property
    def auth_config(self) -> dict[str, Any]:
        """The config that says how to log in: the site's, else that of a library in the site folder."""
        if self.single or "login" in self.config:
            return self.config
        root_config = self.root / CONFIG
        if root_config.is_file():
            config = _read_yaml(root_config)
            if (self.root / LOCAL_CONFIG).is_file():
                config.update(_read_yaml(self.root / LOCAL_CONFIG))
            return config
        return self.config

    @property
    def data_dir(self) -> Path:
        return Path(self.config.get("data") or self.root / DATA_DIR)

    def title(self, lang: str) -> str:
        return text(self.config.get("title"), lang, self.root.name)

    def course(self, cid: str, media: list[str] | None = None) -> Any:
        """The course ``cid``: a ``Library`` or a ``Book``. ``KeyError`` when there is none."""
        root = self.courses[cid]
        if course_kind(root) == "book":
            from .book import load_book

            return load_book(root)
        return load(root, media=media)


def load_shelf(root: str | os.PathLike[str] = ".") -> Shelf:
    """Read the site folder. Raises ``LibraryError`` when it is neither a site nor a library."""
    root = Path(root).resolve()
    path = root / SITE_CONFIG
    if not path.is_file():
        if not (root / CONFIG).is_file():
            raise LibraryError(f"no {CONFIG} or {SITE_CONFIG} in {root}")
        config = _read_yaml(root / CONFIG)
        if (root / LOCAL_CONFIG).is_file():
            config.update(_read_yaml(root / LOCAL_CONFIG))
        cid = str(config.get("id") or "main")
        return Shelf(root=root, config=config, courses={cid if ID_RE.match(cid) else "main": root}, single=True)
    config = _read_yaml(path)
    if (root / SITE_LOCAL_CONFIG).is_file():
        config.update(_read_yaml(root / SITE_LOCAL_CONFIG))
    issues: list[Issue] = []
    courses: dict[str, Path] = {}
    entries = config.get("courses")
    if not isinstance(entries, list):
        entries = []
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict) or not ID_RE.match(str(entry.get("id") or "")) or not entry.get("path"):
            issues.append(Issue("error", SITE_CONFIG, f"course {i + 1} needs id and path"))
            continue
        cid, folder = str(entry["id"]), (root / str(entry["path"])).resolve()
        if cid in courses:
            issues.append(Issue("error", SITE_CONFIG, f"course {cid!r} is listed twice"))
        elif not (folder / CONFIG).is_file():
            issues.append(Issue("error", SITE_CONFIG, f"course {cid!r}: no {CONFIG} in {entry['path']}"))
        else:
            courses[cid] = folder
    if not courses:
        raise LibraryError(f"{SITE_CONFIG}: no course (courses: [{{id, path}}, …])")
    if config.get("default") is not None and config["default"] not in courses:
        issues.append(Issue("error", SITE_CONFIG, f"default: unknown course {config['default']!r}"))
    return Shelf(root=root, config=config, courses=courses, single=False, issues=issues)


__all__ = ["Shelf", "load_shelf", "text", "course_kind", "Library"]
