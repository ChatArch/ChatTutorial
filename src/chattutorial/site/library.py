"""Tutorial libraries: a folder of Markdown topics and lessons plus one config file.

Layout::

    tutorial.yml          site title, intro, language, topic order, media folders, comments, status names, tag groups
    tutorial.local.yml    optional local overrides (not meant for git), merged over tutorial.yml
    topics/<id>.md        one unit; front matter: title, title_en, summary, lessons: [lesson ids]; body: the unit's intro
    lessons/<id>.md       front matter: title, title_en, video, duration, status, date, chapters, links, summary,
                          cover, tags: {group: value or [values]}, needs: [lesson ids], level: advanced, lab
    exercises/<id>.md     optional exercises of a lesson: ``## title``, the question, ``### answer``, the answer

Media folders are searched with their sub-folders, so a media library may be organised in folders. A lesson's cover
image is ``cover`` (a file name) or else the image next to its video with the same name (.jpg, .jpeg, .png, .webp).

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
LEVELS = ("core", "advanced")
ANSWER_TITLES = ("答案", "answer")
SOURCE_TITLES = ("出处", "参考", "参考文献", "参考资料", "sources", "references", "further reading")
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


def split_sources(body: str) -> tuple[str, str]:
    """``(text, sources)``: the ``## `` sections named as sources (``出处``, ``References``, …) apart from the rest."""
    text: list[str] = []
    sources: list[str] = []
    target, fenced = text, False
    for line in body.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if line.startswith("## ") and not fenced:
            target = sources if line[3:].strip().lower() in SOURCE_TITLES else text
        target.append(line)
    return "\n".join(text).strip(), "\n".join(sources).strip()


def parse_exercises(text: str) -> list[Exercise]:
    """Exercises from Markdown: each ``## `` heading starts one; ``### 答案`` / ``### Answer`` starts its answer."""
    out: list[Exercise] = []
    in_answer = fenced = False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            out.append(Exercise(title=line[3:].strip()))
            in_answer = False
            continue
        if not out:
            continue
        if not fenced and line.startswith("### ") and line[4:].strip().lower() in ANSWER_TITLES:
            in_answer = True
            continue
        if in_answer:
            out[-1].answer += line + "\n"
        else:
            out[-1].question += line + "\n"
    for e in out:
        e.question, e.answer = e.question.strip(), e.answer.strip()
    return out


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
class Exercise:
    title: str
    question: str = ""
    answer: str = ""


@dataclass
class Chapter:
    at: float
    title: str


@dataclass
class TagGroup:
    """A tag group from ``tutorial.yml`` → ``tags``: ``{label, values: {id: label | {label, note}}, min, max, primary}``.

    ``primary``: the first value of a lesson is its main one (grouping uses it alone).
    """
    id: str
    label: str
    values: dict[str, str]
    notes: dict[str, str] = field(default_factory=dict)
    min: int = 0
    max: int | None = None
    primary: bool = False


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
    cover: str | None = None
    tags: dict[str, list[str]] = field(default_factory=dict)
    needs: list[str] = field(default_factory=list)          # lessons to watch first
    level: str = "core"                                     # core (the main line) or advanced
    lab: list[dict[str, str]] = field(default_factory=list)
    exercises: list[Exercise] = field(default_factory=list)
    body: str = ""
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class Topic:
    id: str
    title: str
    path: Path
    title_en: str = ""
    summary: str = ""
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
    tag_groups: dict[str, TagGroup] = field(default_factory=dict)
    _media_index: dict[str, Path] | None = field(default=None, repr=False)
    kind = "lessons"

    @property
    def title(self) -> str:
        t = self.config.get("title")
        if isinstance(t, dict):                       # {zh: …, en: …}
            t = t.get(self.lang) or next(iter(t.values()), None)
        return str(t or self.root.name)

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

    def reading_order(self) -> list[str]:
        """Every lesson of the units, in unit order, then lesson order; each lesson once."""
        return list(dict.fromkeys(lid for t in self.topic_order() for lid in t.lessons if lid in self.lessons))

    def sequence(self) -> list[str]:
        """Lessons with a video, in reading order; each lesson once."""
        return [lid for lid in self.reading_order() if self.find_media(self.lessons[lid].video)]

    def numbers(self) -> dict[str, str]:
        """``{lesson id: "2.3"}`` for the lessons with a video; units without one get no number."""
        out: dict[str, str] = {}
        playable = set(self.sequence())
        unit = 0
        for t in self.topic_order():
            ids = [lid for lid in t.lessons if lid in playable]
            if not ids:
                continue
            unit += 1
            for k, lid in enumerate(ids, 1):
                out.setdefault(lid, f"{unit}.{k}")
        return out

    @property
    def guide_config(self) -> dict:
        """``guide`` as ``{file, title}``; a plain file name is short for ``{file: name}``."""
        g = self.config.get("guide")
        return g if isinstance(g, dict) else {"file": g} if g else {}

    @property
    def guide(self) -> Path | None:
        """The course's introduction film (``guide``), if its file is there."""
        name = self.guide_config.get("file")
        return self.find_media(str(name)) if name else None

    def review_target(self, lid: str) -> Lesson | None:
        """The guide is reviewable, but is not a lesson in the course sequence."""
        if lid == "_guide" and self.guide:
            return Lesson(lid, self.guide_config.get("title") or "Guide", self.root / "tutorial.yml",
                          video=str(self.guide_config["file"]))
        return self.lessons.get(lid)

    def find_media(self, name: str | None) -> Path | None:
        """A file by name in the media folders (the folder itself first, then its sub-folders; first folder wins)."""
        if not name:
            return None
        for d in self.media_dirs:
            p = d / name
            if p.is_file():
                return p
        if self._media_index is None:
            index: dict[str, Path] = {}
            for d in self.media_dirs:
                if d.is_dir():
                    for f in sorted(d.rglob("*")):
                        if f.is_file() and not any(part.startswith(".") for part in f.relative_to(d).parts):
                            index.setdefault(f.name, f)
            self._media_index = index
        return self._media_index.get(Path(name).name)

    def cover_of(self, lesson: Lesson) -> Path | None:
        if lesson.cover:
            return self.find_media(lesson.cover)
        return self.image_beside(self.find_media(lesson.video))

    @staticmethod
    def image_beside(video: Path | None) -> Path | None:
        if not video:
            return None
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            p = video.with_suffix(ext)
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


def _links(items: Any, what: str, where: str, issues: list[Issue]) -> list[dict[str, str]]:
    """A list of ``{title, url, note}``; entries without a usable url become issues."""
    if items is None:
        return []
    if not isinstance(items, list):
        issues.append(Issue("error", where, f"{what} must be a list"))
        return []
    out = []
    for i, ln in enumerate(items):
        if not isinstance(ln, dict) or not ln.get("url"):
            issues.append(Issue("error", where, f"{what} {i + 1} needs url"))
            continue
        out.append({"title": str(ln.get("title") or ln["url"]), "url": str(ln["url"]),
                    **({"note": str(ln["note"])} if ln.get("note") else {})})
    return out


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
        lesson.cover = str(meta["cover"]) if meta.get("cover") else None
        raw_tags = meta.get("tags") or {}
        if not isinstance(raw_tags, dict):
            issues.append(Issue("error", where, "tags must be a mapping of group to values"))
            raw_tags = {}
        for g, v in raw_tags.items():
            vals = v if isinstance(v, list) else ([] if v is None else [v])
            lesson.tags[str(g)] = [str(x) for x in vals]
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
        lesson.links = _links(meta.get("links"), "link", where, issues)
        lesson.lab = _links(meta.get("lab"), "lab", where, issues)
        needs = meta.get("needs") or []
        lesson.needs = [str(x) for x in (needs if isinstance(needs, list) else [needs])]
        lesson.level = str(meta.get("level") or "core")
        if lesson.level not in LEVELS:
            issues.append(Issue("error", where, f"level must be one of {', '.join(LEVELS)}"))
            lesson.level = "core"
        lessons[lid] = lesson

    for path in sorted((root / "exercises").glob("*.md")):
        where = f"exercises/{path.name}"
        if path.stem not in lessons:
            issues.append(Issue("error", where, f"unknown lesson {path.stem!r}"))
            continue
        exercises = parse_exercises(path.read_text(encoding="utf-8"))
        if not exercises:
            issues.append(Issue("error", where, "no exercise (each starts with a ## heading)"))
        for e in exercises:
            for part in ("question", "answer"):
                if not getattr(e, part):
                    issues.append(Issue("error", where, f"{e.title!r} has no {part}"))
        lessons[path.stem].exercises = exercises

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
                      title_en=str(meta.get("title_en") or ""), summary=str(meta.get("summary") or ""),
                      lessons=[str(x) for x in meta.get("lessons") or []])
        if not meta.get("title"):
            issues.append(Issue("error", where, "missing title"))
        for lid in topic.lessons:
            if lid not in lessons:
                issues.append(Issue("error", where, f"unknown lesson {lid!r}"))
        topic.lessons = [lid for lid in topic.lessons if lid in lessons]
        topics[tid] = topic

    tag_groups: dict[str, TagGroup] = {}
    raw_groups = config.get("tags") or {}
    if not isinstance(raw_groups, dict):
        issues.append(Issue("error", CONFIG, "tags must be a mapping of tag groups"))
        raw_groups = {}
    for gid, g in raw_groups.items():
        if not isinstance(g, dict) or not isinstance(g.get("values"), dict) or not ID_RE.match(str(gid)):
            issues.append(Issue("error", CONFIG, f"tag group {gid!r} needs an id and values"))
            continue
        values, notes = {}, {}
        for vid, v in g["values"].items():
            if isinstance(v, dict):
                values[str(vid)] = str(v.get("label") or vid)
                if v.get("note"):
                    notes[str(vid)] = str(v["note"])
            else:
                values[str(vid)] = str(v if v is not None else vid)
        mx = g.get("max")
        tag_groups[str(gid)] = TagGroup(id=str(gid), label=str(g.get("label") or gid), values=values, notes=notes,
                                       min=int(g.get("min") or 0), max=int(mx) if mx is not None else None,
                                       primary=bool(g.get("primary")))
    for lesson in lessons.values():
        where = f"lessons/{lesson.id}.md"
        for gid, vals in lesson.tags.items():
            group = tag_groups.get(gid)
            if group is None:
                issues.append(Issue("error", where, f"unknown tag group {gid!r}"))
                continue
            for v in vals:
                if v not in group.values:
                    issues.append(Issue("error", where, f"{gid}: {v!r} is not in the vocabulary"))
            if len(set(vals)) != len(vals):
                issues.append(Issue("error", where, f"{gid}: repeated value"))
        for group in tag_groups.values():
            n = len(lesson.tags.get(group.id, []))
            if n < group.min:
                issues.append(Issue("error", where, f"{group.id}: needs at least {group.min}"))
            if group.max is not None and n > group.max:
                issues.append(Issue("error", where, f"{group.id}: at most {group.max}"))

    for tid in config.get("topics") or []:
        if tid not in topics:
            issues.append(Issue("error", CONFIG, f"unknown topic {tid!r}"))
    listed = {lid for t in topics.values() for lid in t.lessons}
    for lid in lessons:
        if lid not in listed:
            issues.append(Issue("warning", f"lessons/{lid}.md", "not in any topic"))
    sections = config.get("sections") or []
    if not isinstance(sections, list) or not all(isinstance(x, dict) and x.get("title") and x.get("text") for x in sections):
        issues.append(Issue("error", CONFIG, "sections must be a list of {title, text}"))
        config["sections"] = []
    config["resources"] = _links(config.get("resources"), "resources", CONFIG, issues)
    comments = config.get("comments")
    if comments is not None and not (isinstance(comments, dict) and comments.get("api") and comments.get("site")):
        issues.append(Issue("error", CONFIG, "comments needs api and site"))
    return Library(root=root, config=config, topics=topics, lessons=lessons, issues=issues, media_dirs=media_dirs,
                   tag_groups=tag_groups)
