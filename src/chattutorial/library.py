"""Tutorial libraries: a folder of Markdown topics and lessons plus one config file.

Layout::

    tutorial.yml          site title, intro, language, topic order, media folders, comments, status names
    tutorial.local.yml    optional local overrides (not meant for git), merged over tutorial.yml
    topics/<id>.md        front matter: title, title_en, lessons: [lesson ids]; body: the topic's intro
    lessons/<id>.md       front matter: title, title_en, video, duration, status, date, chapters, links, summary

Ids are file names without ``.md`` (letters, digits, ``-`` and ``_``).
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CONFIG = "tutorial.yml"
LOCAL_CONFIG = "tutorial.local.yml"
DATA_DIR = ".chattutorial"
STATUSES = ("accepted", "review", "making", "planned")
STATUS_LABELS = {
    "zh": {"accepted": "已验收", "review": "待看", "making": "制作中", "planned": "未开工"},
    "en": {"accepted": "Accepted", "review": "In review", "making": "In production", "planned": "Planned"},
}
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
_FRONT = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.S)


class LibraryError(Exception):
    """Raised when a library cannot be read at all (missing config, broken YAML)."""


def split_front_matter(text: str) -> tuple[dict[str, Any], str]:
    """Return ``(front matter, body)`` of a Markdown file; a file without front matter has ``{}``."""
    m = _FRONT.match(text)
    if not m:
        return {}, text
    data = yaml.safe_load(m.group(1)) or {}
    if not isinstance(data, dict):
        raise LibraryError("front matter must be a mapping")
    return data, text[m.end():]


def join_front_matter(meta: dict[str, Any], body: str) -> str:
    """Write front matter and body back into one Markdown text (keys keep their order)."""
    head = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=1000).strip()
    return f"---\n{head}\n---\n{body if body.startswith(chr(10)) else chr(10) + body}"


def parse_time(value: Any) -> float | None:
    """Seconds from ``83``, ``83.5``, ``"1:23"``, ``"1:23.5"`` or ``"1:02:03"``; ``None`` if unreadable."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    parts = str(value).strip().split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return None
    if not 1 <= len(nums) <= 3:
        return None
    total = 0.0
    for n in nums:
        total = total * 60 + n
    return total


def format_time(seconds: float) -> str:
    """``m:ss`` (or ``h:mm:ss``) for a number of seconds."""
    s = int(round(seconds))
    h, rest = divmod(s, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


@dataclass
class Chapter:
    at: float
    title: str


@dataclass
class Lesson:
    id: str
    title: str
    path: Path
    title_en: str = ""
    video: str | None = None
    duration: float | None = None
    status: str = "planned"
    date: str = ""
    summary: str = ""
    chapters: list[Chapter] = field(default_factory=list)
    links: list[dict[str, str]] = field(default_factory=list)
    body: str = ""
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class Topic:
    id: str
    title: str
    path: Path
    title_en: str = ""
    lessons: list[str] = field(default_factory=list)
    body: str = ""


@dataclass
class Issue:
    level: str          # "error" or "warning"
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.level}: {self.where}: {self.message}"


@dataclass
class Library:
    root: Path
    config: dict[str, Any]
    topics: dict[str, Topic]
    lessons: dict[str, Lesson]
    issues: list[Issue]
    media_dirs: list[Path]

    @property
    def title(self) -> str:
        return str(self.config.get("title") or self.root.name)

    @property
    def lang(self) -> str:
        return "en" if self.config.get("lang") == "en" else "zh"

    @property
    def data_dir(self) -> Path:
        return Path(self.config.get("data") or self.root / DATA_DIR)

    def status_labels(self) -> dict[str, str]:
        labels = dict(STATUS_LABELS[self.lang])
        labels.update({k: str(v) for k, v in (self.config.get("statuses") or {}).items() if k in STATUSES})
        return labels

    def topic_order(self) -> list[Topic]:
        order = [t for t in self.config.get("topics") or [] if t in self.topics]
        order += sorted(t for t in self.topics if t not in order)
        return [self.topics[t] for t in order]

    def sequence(self) -> list[str]:
        """Lessons with a video, in reading order (topic order, then lesson order); each lesson once."""
        seen: list[str] = []
        for t in self.topic_order():
            for lid in t.lessons:
                lesson = self.lessons.get(lid)
                if lesson and self.find_media(lesson.video) and lid not in seen:
                    seen.append(lid)
        return seen

    def find_media(self, name: str | None) -> Path | None:
        if not name:
            return None
        for d in self.media_dirs:
            p = d / name
            if p.is_file():
                return p
        return None

    def subtitles_of(self, lesson: Lesson) -> Path | None:
        video = self.find_media(lesson.video)
        if not video:
            return None
        srt = video.with_suffix(".srt")
        return srt if srt.is_file() else None

    def topics_of(self, lesson_id: str) -> list[Topic]:
        return [t for t in self.topic_order() if lesson_id in t.lessons]


def _read_yaml(path: Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise LibraryError(f"{path.name}: {exc}") from exc
    if not isinstance(data, dict):
        raise LibraryError(f"{path.name}: must be a mapping")
    return data


def load(root: str | os.PathLike[str] = ".", media: list[str] | None = None) -> Library:
    """Read a library. Problems in single files become ``issues``; only a missing or broken config raises."""
    root = Path(root).resolve()
    cfg_path = root / CONFIG
    if not cfg_path.is_file():
        raise LibraryError(f"no {CONFIG} in {root}")
    config = _read_yaml(cfg_path)
    if (root / LOCAL_CONFIG).is_file():
        config.update(_read_yaml(root / LOCAL_CONFIG))
    issues: list[Issue] = []

    dirs = list(media or [])
    env = os.environ.get("CHATTUTORIAL_MEDIA")
    if env:
        dirs += [d for d in env.split(os.pathsep) if d]
    cfg_media = config.get("media") or []
    if isinstance(cfg_media, str):
        cfg_media = [cfg_media]
    dirs += [str(d) for d in cfg_media]
    media_dirs = [(root / Path(d).expanduser()).resolve() for d in dirs]

    lessons: dict[str, Lesson] = {}
    for path in sorted((root / "lessons").glob("*.md")):
        lid = path.stem
        where = f"lessons/{path.name}"
        if not ID_RE.match(lid):
            issues.append(Issue("error", where, "file name is not a valid id"))
            continue
        try:
            meta, body = split_front_matter(path.read_text(encoding="utf-8"))
        except (LibraryError, yaml.YAMLError) as exc:
            issues.append(Issue("error", where, f"front matter: {exc}"))
            continue
        lesson = Lesson(id=lid, title=str(meta.get("title") or ""), path=path, body=body, meta=meta)
        lesson.title_en = str(meta.get("title_en") or "")
        lesson.video = str(meta["video"]) if meta.get("video") else None
        lesson.duration = parse_time(meta.get("duration")) if meta.get("duration") is not None else None
        lesson.status = str(meta.get("status") or ("review" if lesson.video else "planned"))
        lesson.date = str(meta.get("date") or "")
        lesson.summary = str(meta.get("summary") or "")
        if not lesson.title:
            issues.append(Issue("error", where, "missing title"))
            lesson.title = lid
        if lesson.status not in STATUSES:
            issues.append(Issue("error", where, f"status must be one of {', '.join(STATUSES)}"))
        for i, ch in enumerate(meta.get("chapters") or []):
            at = parse_time(ch.get("at")) if isinstance(ch, dict) else None
            if at is None or not isinstance(ch, dict) or not ch.get("title"):
                issues.append(Issue("error", where, f"chapter {i + 1} needs at and title"))
                continue
            lesson.chapters.append(Chapter(at=at, title=str(ch["title"])))
        for i, ln in enumerate(meta.get("links") or []):
            if not isinstance(ln, dict) or not ln.get("url"):
                issues.append(Issue("error", where, f"link {i + 1} needs url"))
                continue
            lesson.links.append({"title": str(ln.get("title") or ln["url"]), "url": str(ln["url"])})
        lessons[lid] = lesson

    topics: dict[str, Topic] = {}
    for path in sorted((root / "topics").glob("*.md")):
        tid = path.stem
        where = f"topics/{path.name}"
        if not ID_RE.match(tid):
            issues.append(Issue("error", where, "file name is not a valid id"))
            continue
        try:
            meta, body = split_front_matter(path.read_text(encoding="utf-8"))
        except (LibraryError, yaml.YAMLError) as exc:
            issues.append(Issue("error", where, f"front matter: {exc}"))
            continue
        topic = Topic(id=tid, title=str(meta.get("title") or tid), path=path, body=body,
                      title_en=str(meta.get("title_en") or ""), lessons=[str(x) for x in meta.get("lessons") or []])
        if not meta.get("title"):
            issues.append(Issue("error", where, "missing title"))
        for lid in topic.lessons:
            if lid not in lessons:
                issues.append(Issue("error", where, f"unknown lesson {lid!r}"))
        topic.lessons = [lid for lid in topic.lessons if lid in lessons]
        topics[tid] = topic

    for tid in config.get("topics") or []:
        if tid not in topics:
            issues.append(Issue("error", CONFIG, f"unknown topic {tid!r}"))
    listed = {lid for t in topics.values() for lid in t.lessons}
    for lid in lessons:
        if lid not in listed:
            issues.append(Issue("warning", f"lessons/{lid}.md", "not in any topic"))
    comments = config.get("comments")
    if comments is not None and not (isinstance(comments, dict) and comments.get("api") and comments.get("site")):
        issues.append(Issue("error", CONFIG, "comments needs api and site"))
    return Library(root=root, config=config, topics=topics, lessons=lessons, issues=issues, media_dirs=media_dirs)
