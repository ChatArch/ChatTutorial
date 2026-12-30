"""``chattutorial serve``: the tutorial site, served from a library folder with the standard library only.

Routes::

    GET  /                                   the site (a single page; routes after #)
    GET  /static/<file>                      the site's scripts, styles and the comment widget
    GET  /api/shelf                          the site's title and its courses
    GET  /api/courses/<course>/site          one course: a library's home page text, units and lessons, or a book's contents
    GET  /api/courses/<course>/chapters/<id> one chapter of a book (``?lang=``): text, sections, neighbours
    GET  /c/<course>/assets/<file>           a book's own styles, scripts and images
    GET  /site-assets/<file>                 the site's own images (covers on the home page), from its assets/ folder

The routes below are those of the site's default course. Every one of them also exists for a named course:
``/api/courses/<course>/lessons/…`` and ``/c/<course>/media/…``, ``/c/<course>/guide``.

    GET  /api/site                           title, home page text, units, every lesson
    GET  /api/lessons/<id>                   one lesson: text, exercises, chapters, links, sentences, neighbours
    GET  /api/lessons/<id>/images/<name>    private feedback image
    POST /api/lessons/<id>/feedback          {at, cue, body, images?} -> new comment
    PUT  /api/lessons/<id>/feedback[/<comment id>]  buffer a part of a large submission
    PATCH/DELETE /api/lessons/<id>/feedback/<comment id>   {body?, status?, reply?, images?}
    GET  /media/<id>                         the lesson's video (HTTP range requests)
    GET  /media/<id>/cover                   the lesson's cover image
    GET  /guide, /guide/cover                the course's introduction film (``guide`` in the config) and its cover
    PUT/DELETE /api/lessons/<id>/verdict     {result: pass | change, note} -> the review verdict
    POST /api/lessons/<id>/comments {body}, DELETE /api/lessons/<id>/comments/<comment id>   local comments
    POST /api/login {name, password}, POST /api/logout

The library is read again on every request, so edited or imported lessons appear on reload. The site is read-only
until someone logs in (see ``chattutorial.site.auth``), and review data (status, date, sentence feedback, verdicts) is sent
only to logged-in users; feedback writes are refused without a login, when the config sets
``feedback: false`` or when the server runs with ``read_only``. Every write needs the header
``X-ChatTutorial-Request: 1``, which a page on another site cannot send.
"""

from __future__ import annotations

import json
import mimetypes
import re
import threading
import traceback
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from .. import __version__
from . import auth
from .attachments import IMAGE_NAME, image_names
from .feedback import FeedbackStore, place
from .book import Book, outline
from .library import Library, split_sources
from .markdown import render
from .shelf import Shelf, load_shelf, text
from .notes import Comments, Verdicts
from .parts import MAX_PART, ReviewParts
from .media import read_srt

STATIC = Path(__file__).resolve().parent / "static"
MAX_BODY = MAX_PART
_feedback_lock = threading.Lock()


def _mtime(path: Path | None) -> str | None:
    if not path:
        return None
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def lesson_summary(lib: Library, lid: str) -> dict[str, Any]:
    """What every visitor sees of a lesson in lists."""
    ls = lib.lessons[lid]
    return {"id": ls.id, "title": ls.title, "title_en": ls.title_en, "duration": ls.duration, "summary": ls.summary,
            "video": bool(ls.video and lib.find_media(ls.video)), "cover": _mtime(lib.cover_of(ls)), "tags": ls.tags,
            "level": ls.level, "needs": [x for x in ls.needs if x in lib.lessons],
            "topics": [t.id for t in lib.topics_of(lid)]}


def verdict_info(raw: dict[str, Any] | None, media_version: str | None) -> dict[str, Any] | None:
    """Annotate a stored verdict with whether a newer video file has superseded it."""
    if not raw:
        return None
    stale = bool(raw.get("media") and media_version and raw["media"] != media_version)
    return {**raw, "stale": stale}


def effective_status(base_status: str, verdict: dict[str, Any] | None) -> str:
    """Effective review status: a fresh manual verdict overrides the file status; a newer video drops back to review."""
    if not verdict:
        return base_status
    if verdict.get("stale"):
        return "review" if base_status in ("accepted", "review") or verdict.get("result") in ("pass", "change") else base_status
    if verdict.get("result") == "pass":
        return "accepted"
    if verdict.get("result") == "change":
        return "review"
    return base_status


def guide_base_status(lib: Library) -> str:
    return "accepted" if lib.guide_config.get("accepted") else "review"


def review_summary(lib: Library, lid: str, store: FeedbackStore, verdicts: dict[str, Any]) -> dict[str, Any]:
    """What only logged-in users see: effective status, file status, date, feedback/comment counts, verdict."""
    ls = lib.lessons[lid]
    comments = store.load(lid)["comments"]
    video = lib.find_media(ls.video)
    verdict = verdict_info(verdicts.get(lid), _mtime(video))
    return {"status": effective_status(ls.status, verdict), "file_status": ls.status, "date": ls.date,
            "feedback": {"total": len(comments), "open": sum(1 for c in comments if c.get("status") == "open")},
            "comments": len(Comments(lib.data_dir).load(lid)), "verdict": verdict}


def open_feedback(lib: Library, store: FeedbackStore) -> list[dict[str, Any]]:
    ids = (["_guide"] if lib.guide else []) + lib.reading_order()
    return [{"lesson": lid, **{k: c.get(k) for k in ("id", "at", "quote", "body", "who", "created")}}
            for lid in ids for c in store.load(lid)["comments"] if c.get("status") == "open"]


def shelf_brief(shelf: Shelf, lang: str) -> dict[str, Any]:
    """What every page needs of the site: its name, languages and whether it has more than one course."""
    github = str((shelf.auth_config or {}).get("github") or shelf.config.get("github") or "")
    return {"title": shelf.title(lang), "subtitle": text(shelf.config.get("subtitle"), lang), "lang": shelf.lang,
            "langs": shelf.langs, "single": len(shelf.courses) == 1, "default": shelf.default,
            "github": github if github.startswith("https://") else None}


def _site_asset(shelf: Shelf, rel: str) -> Path | None:
    """A file in the site's assets/ folder, or None: never a path that leaves it."""
    base = (shelf.root / "assets").resolve()
    target = (base / rel).resolve()
    return target if rel and target.is_relative_to(base) and target.is_file() else None


def shelf_data(shelf: Shelf, media: list[str] | None = None, read_only: bool = False, user: str | None = None,
               lang: str | None = None) -> dict[str, Any]:
    """The home page of a site with several courses: one entry per course."""
    lang = lang if lang in shelf.langs else shelf.lang
    courses = []
    course_meta = {str(x.get("id")): x for x in shelf.config.get("courses") or [] if isinstance(x, dict)}
    for cid in shelf.courses:
        c = shelf.course(cid, media)
        meta = course_meta.get(cid, {})
        entry = {"id": cid, "kind": c.kind, "title": text(c.config.get("title"), lang, cid),
                 "subtitle": text(c.config.get("subtitle"), lang),
                 "summary": text(c.config.get("summary") or c.config.get("intro"), lang),
                 "label": text(c.config.get("label"), lang), "cover": None}
        if isinstance(c, Book):
            shown = c.language(lang)
            chapters = c.chapters(shown)
            cover = str(c.config.get("cover") or "")
            if cover.startswith("assets/") and c.asset(cover[len("assets/"):]):
                entry["cover"] = f"/c/{cid}/{cover}?v={_mtime(c.asset(cover[len('assets/'):]))}"
            entry.update(langs=c.langs, parts=len(c.parts[shown]), chapters=len(chapters),
                         start=str(c.config.get("start") or (chapters[0].id if chapters else "")) or None)
        else:
            seq = c.sequence()
            if c.image_beside(c.guide):
                entry["cover"] = f"/c/{cid}/guide/cover?v={_mtime(c.image_beside(c.guide))}"
            entry.update(langs=[c.lang], lessons=len(seq), seconds=sum(c.lessons[x].duration or 0 for x in seq),
                         start=c.config.get("start") or (seq or [None])[0])
        named_cover = meta.get("cover")
        named = _site_asset(shelf, str(named_cover or ""))
        if named:
            entry["cover"] = f"/site-assets/{named_cover}?v={_mtime(named)}"
        if str(meta.get("site_url") or "").startswith("https://"):
            entry["site_url"] = str(meta["site_url"])
        if user is not None and str(meta.get("private_url") or "").startswith("https://"):
            entry["private_url"] = str(meta["private_url"])
        courses.append(entry)
    # other sites shown beside the courses on the home page: cards that lead out
    sites = []
    for x in shelf.config.get("sites") or []:
        if not (isinstance(x, dict) and str(x.get("url") or "").startswith("https://") and x.get("title")):
            continue
        cover = _site_asset(shelf, str(x.get("cover") or ""))
        site_entry = {"kind": "site", "form": "films" if x.get("form") == "films" else "reading", "url": str(x["url"]),
                      "cover": f"/site-assets/{x['cover']}?v={_mtime(cover)}" if cover else None,
                      **{k: text(x.get(k), lang) for k in ("title", "summary", "label", "size")}}
        if user is not None and str(x.get("private_url") or "").startswith("https://"):
            site_entry["private_url"] = str(x["private_url"])
        sites.append(site_entry)
    sections = [x for x in shelf.config.get("sections") or [] if isinstance(x, dict) and x.get("title") and x.get("text")]
    raw_resources = list(shelf.config.get("resources") or [])
    if user is not None:
        raw_resources.extend(shelf.config.get("private_resources") or [])
    resources = [{"title": text(x.get("title"), lang) or str(x["url"]), "url": str(x["url"]), "note": text(x.get("note"), lang)}
                 for x in raw_resources if isinstance(x, dict) and x.get("url")]
    updates = [{"date": str(x["date"]), "html": render(text(x["text"], lang))}
               for x in shelf.config.get("updates") or [] if isinstance(x, dict) and x.get("date") and x.get("text")]
    return {**shelf_brief(shelf, lang), "intro": render(text(shelf.config.get("intro"), lang)), "courses": courses,
            "updates": updates, "sites": sites,
            "sections": [{"title": text(x["title"], lang), "html": render(text(x["text"], lang))} for x in sections],
            "resources": resources, "user": user, "login": login_info(shelf, read_only), "version": __version__}


def book_data(book: Book, cid: str, shelf: Shelf, read_only: bool = False, user: str | None = None,
              lang: str | None = None) -> dict[str, Any]:
    """A book course: its text for the course page and its contents in one language."""
    asked = lang if lang in shelf.langs else shelf.lang
    lang = book.language(asked)
    links = [{"title": text(x["title"], asked), "url": x["url"], "note": text(x["note"], asked)} for x in book.config.get("links") or []]
    nav = [{**x, "title": text(x["title"], asked)} for x in book.config.get("nav") or []]
    if not nav:
        # One tab for each part, at its first chapter, and the links the course marks as tabs.
        for p in book.parts[lang]:
            first = next((ch for ch in p.chapters if not ch.url), None)
            if first:
                nav.append({"title": re.split("[：:]", p.title)[0].strip(), "chapter": first.id})
        nav += [{"title": text(x["title"], asked), "url": x["url"]} for x in book.config.get("links") or [] if x.get("tab")]
    mark = str(book.config.get("mark") or "")
    source = book.config.get("source")
    chapters = book.chapters(lang)
    styles = book.config.get("styles") or []
    return {
        "id": cid, "kind": "book", "shelf": shelf_brief(shelf, asked),
        "title": text(book.config.get("title"), asked, cid), "subtitle": text(book.config.get("subtitle"), asked),
        "intro": render(text(book.config.get("intro"), asked)), "lang": lang, "langs": book.langs,
        "parts": [{"id": p.id, "title": p.title, "label": p.label, "intro": p.intro,
                   "chapters": [{"id": ch.id, "title": ch.title, "number": ch.number, "label": ch.label, "url": ch.url}
                                for ch in p.chapters]} for p in book.parts[lang]],
        "start": str(book.config.get("start") or (chapters[0].id if chapters else "")) or None,
        "links": links, "nav": nav, "mark": f"/c/{cid}/{mark}" if mark.startswith("assets/") else None,
        "source": {"title": text(source.get("title"), asked), "url": source.get("url"), "note": text(source.get("note"), asked)}
        if isinstance(source, dict) else None,
        "styles": [f"/c/{cid}/{rel}" for rel in ([styles] if isinstance(styles, str) else styles)],
        "script": f"/c/{cid}/{book.config['script']}" if book.config.get("script") else None,
        "user": user, "login": login_info(shelf, read_only), "version": __version__,
    }


def chapter_data(book: Book, cid: str, chapter: str, lang: str | None = None) -> dict[str, Any]:
    lang = book.language(lang)
    seq = book.chapters(lang)
    k = next((i for i, ch in enumerate(seq) if ch.id == chapter), -1)
    body = book.chapter_html(lang, chapter) if k >= 0 else None
    if body is None:
        raise KeyError(chapter)
    part = next(p for p in book.parts[lang] if seq[k] in p.chapters)
    return {"id": chapter, "lang": lang, "title": seq[k].title, "number": seq[k].number, "label": seq[k].label,
            "part": {"id": part.id, "title": part.title, "label": part.label},
            "html": body.replace('href="#/read/', f'href="#/c/{cid}/read/'), "sections": outline(body),
            "prev": seq[k - 1].id if k > 0 else None, "next": seq[k + 1].id if k < len(seq) - 1 else None}


def site_data(lib: Library, read_only: bool = False, user: str | None = None, shelf: Shelf | None = None,
              cid: str | None = None, lang: str | None = None) -> dict[str, Any]:
    comments = lib.config.get("comments")
    lang = lang or lib.lang
    store = FeedbackStore(lib.data_dir)
    lessons = {lid: lesson_summary(lib, lid) for lid in lib.lessons}
    for lid, number in lib.numbers().items():
        lessons[lid]["number"] = number
    review: dict[str, Any] = {}
    guide = {"title": lib.guide_config.get("title"), "media": _mtime(lib.guide),
             "cover": _mtime(lib.image_beside(lib.guide))} if lib.guide else None
    if user is not None:
        verdicts = Verdicts(lib.data_dir).all()
        for lid in lessons:
            lessons[lid].update(review_summary(lib, lid, store, verdicts))
        if guide is not None:
            gv = verdict_info(verdicts.get("_guide"), guide["media"])
            gbase = guide_base_status(lib)
            guide.update(status=effective_status(gbase, gv), file_status=gbase, verdict=gv)
        review = {"statuses": lib.status_labels(), "open_feedback": open_feedback(lib, store)}
    return {
        **review,
        "id": cid, "kind": "lessons", "shelf": shelf_brief(shelf, lang) if shelf else None,
        "title": text(lib.config.get("title"), lang, lib.root.name), "subtitle": text(lib.config.get("subtitle"), lang),
        "intro": render(text(lib.config.get("intro"), lang)), "lang": lib.lang,
        "sections": [{"title": str(x["title"]), "html": render(str(x["text"]))} for x in lib.config.get("sections") or []],
        "resources": lib.config.get("resources") or [],
        "guide": guide,
        "start": lib.config.get("start") or (lib.sequence() or [None])[0],
        "topics": [{"id": t.id, "title": t.title, "title_en": t.title_en, "summary": t.summary, "intro": render(t.body.strip()),
                    "lessons": t.lessons} for t in lib.topic_order()],
        "lessons": lessons,
        "tags": [{"id": g.id, "label": g.label, "primary": g.primary,
                  "values": [{"id": k, "label": v, "note": g.notes.get(k, "")} for k, v in g.values.items()]}
                 for g in lib.tag_groups.values()],
        "sequence": lib.sequence(),
        "feedback": feedback_enabled(lib, read_only) and user is not None,
        "user": user,
        "login": login_info(shelf or lib, read_only),
        "comments": {"api": str(comments["api"]), "site": str(comments["site"])} if isinstance(comments, dict) and comments.get("api") and comments.get("site") else None,
        "version": __version__,
    }


def login_info(lib: Library | Shelf, read_only: bool) -> dict[str, Any] | None:
    """What the page's login button does: None (no button), accounts (a form) or a gateway's links."""
    m = auth.mode(lib.auth_config if isinstance(lib, Shelf) else lib.config)
    if read_only or m["kind"] == "none":
        return None
    if m["kind"] == "header":
        return {"kind": "header", "url": m.get("url"), "logout_url": m.get("logout_url")}
    return {"kind": "accounts", "ready": bool(auth.Accounts(lib.data_dir).load())}   # a site's data folder holds its accounts


def feedback_enabled(lib: Library, read_only: bool) -> bool:
    return not read_only and lib.config.get("feedback", True) is not False


def lesson_data(lib: Library, lid: str, user: str | None = None) -> dict[str, Any]:
    ls = lib.review_target(lid)
    if ls is None:
        raise KeyError(lid)
    video = lib.find_media(ls.video)
    cues = read_srt(lib.subtitles_of(ls)) if video else []
    seq = lib.sequence()
    k = seq.index(lid) if lid in seq else -1
    comments = []
    media_version = _mtime(video)
    store = FeedbackStore(lib.data_dir)
    for c in store.load(lid)["comments"] if user is not None else []:
        pos = place(c, cues)
        comments.append({**c, "place": pos, "old": bool(c.get("media")) and c.get("media") != media_version})
    review = {
        "cues": [{"i": c.index, "start": c.start, "end": c.end, "text": c.text, "extra": c.extra} for c in cues],
        "media": media_version,
        "comments": comments,
    }
    if lid == "_guide":
        extra: dict[str, Any] = {}
        if user is not None:
            gv = verdict_info(Verdicts(lib.data_dir).get("_guide"), media_version)
            gbase = guide_base_status(lib)
            extra = {"status": effective_status(gbase, gv), "file_status": gbase, "verdict": gv}
        return {"id": lid, "chapters": [], "cover": _mtime(lib.image_beside(video)), **extra, **review}
    discussion = Comments(lib.data_dir).load(lid)
    for entry in discussion:
        if "@" in entry.get("who", ""):
            entry["who"] = "Editor" if lib.lang == "en" else "编辑"
    text, sources = split_sources(ls.body)
    return {
        **lesson_summary(lib, lid),
        **(review_summary(lib, lid, store, Verdicts(lib.data_dir).all()) if user is not None else {}),
        "body": render(text),
        "sources": render(sources),
        "exercises": [{"title": e.title, "question": render(e.question), "answer": render(e.answer)} for e in ls.exercises],
        "lab": ls.lab,
        "chapters": [{"at": ch.at, "title": ch.title} for ch in ls.chapters],
        "links": ls.links,
        **review,  # replaces the summary's count of local comments
        "discussion": discussion,
        "prev": seq[k - 1] if k > 0 else None,
        "next": seq[k + 1] if 0 <= k < len(seq) - 1 else None,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = f"ChatTutorial/{__version__}"
    library_root: Path
    media: list[str] = []
    read_only = False
    quiet = False
    secure_cookie = False
    sessions: auth.Sessions
    parts: ReviewParts

    def log_message(self, fmt: str, *args: Any) -> None:   # noqa: D401 - keep the console readable
        if not self.quiet:
            super().log_message(fmt, *args)

    # -------------------------------------------------------------- helpers
    cid: str | None = None
    _shelf: Shelf | None = None
    _course: tuple | None = None            # the course read for this request

    def shelf(self) -> Shelf:
        if self._shelf is None:
            self._shelf = load_shelf(self.library_root)
        return self._shelf

    def course(self) -> Library | Book | None:
        """The course of this request (``self.cid``, else the site's default); None when there is no such course."""
        if self._course is None:
            shelf = self.shelf()
            try:
                self._course = (shelf.course(self.cid or shelf.default, self.media),)
            except KeyError:
                self._course = (None,)
        return self._course[0]

    def lib(self) -> Library:
        """The request's course as a library of lessons; a book has no lessons, so its lesson routes answer 404."""
        c = self.course()
        if not isinstance(c, Library):
            raise LookupError("no lessons here")
        return c

    def split(self, path: str) -> str:
        """Set ``self.cid`` from ``/api/courses/<id>/…`` or ``/c/<id>/…`` and return the rest as a default-course path."""
        self.cid = self._course = None
        m = re.fullmatch(r"/api/courses/([A-Za-z0-9_-]+)(/.*)", path)
        if m:
            self.cid = m.group(1)
            return "/api" + m.group(2)
        m = re.fullmatch(r"/c/([A-Za-z0-9_-]+)(/.*)", path)
        if m:
            self.cid = m.group(1)
            return m.group(2)
        return path

    def send(self, code: int, body: Any, ctype: str = "application/json; charset=utf-8") -> None:
        data = body if isinstance(body, bytes) else (body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode())
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def error(self, code: int, message: str) -> None:
        self.send(code, {"error": message})

    def user(self, lib: Any = None) -> str | None:
        """The logged-in user, or None. With ``login: false`` everyone is the user “user”."""
        m = auth.mode(self.shelf().auth_config)
        if m["kind"] == "none":
            return "user"
        if m["kind"] == "header":
            name = (self.headers.get(m["header"]) or "").strip()
            return name or None
        return self.sessions.user(auth.cookie_value(self.headers.get("Cookie")))

    def raw_body(self) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 <= n <= MAX_BODY:
            raise ValueError("body too large")
        return self.rfile.read(n)

    def body(self, raw: bytes | None = None) -> dict[str, Any]:
        if raw is None:
            raw = self.raw_body()
        data = json.loads(raw or b"{}")
        if not isinstance(data, dict):
            raise ValueError("body must be an object")
        return data

    # -------------------------------------------------------------- routes
    def do_HEAD(self) -> None:
        self.do_GET()

    def do_GET(self) -> None:
        self.cid = self._shelf = self._course = None
        url = urlparse(self.path)
        path = unquote(url.path)
        lang = (parse_qs(url.query).get("lang") or [None])[0]
        try:
            if path in ("/", "/index.html"):
                return self.static("index.html")
            if path.startswith("/static/"):
                return self.static(path[len("/static/"):])
            if path == "/api/shelf":
                return self.send(200, shelf_data(self.shelf(), self.media, self.read_only, self.user(), lang))
            if path.startswith("/site-assets/"):
                asset = _site_asset(self.shelf(), path[len("/site-assets/"):])
                return self.file_range(asset) if asset else self.error(404, "not found")
            path = self.split(path)
            shelf, course = self.shelf(), self.course()
            if course is None:
                return self.error(404, "no such course")
            cid = self.cid or shelf.default
            if path == "/api/site":
                if isinstance(course, Book):
                    return self.send(200, book_data(course, cid, shelf, self.read_only, self.user(), lang))
                return self.send(200, site_data(course, self.read_only, self.user(), shelf, cid, lang))
            m = re.fullmatch(r"/api/chapters/([A-Za-z0-9_-]+)", path)
            if m and isinstance(course, Book):
                try:
                    return self.send(200, chapter_data(course, cid, m.group(1), lang))
                except KeyError:
                    return self.error(404, "no such chapter")
            if path.startswith("/assets/") and isinstance(course, Book):
                asset = course.asset(path[len("/assets/"):])
                return self.file_range(asset) if asset else self.error(404, "not found")
            m = re.fullmatch(r"/api/lessons/([A-Za-z0-9_-]+)", path)
            if m:
                lib = self.lib()
                lid, user = m.group(1), self.user(lib)
                if not lib.review_target(lid) or (lid == "_guide" and user is None):
                    return self.error(404, "no such lesson")
                return self.send(200, lesson_data(lib, lid, user))
            m = re.fullmatch(r"/api/lessons/([A-Za-z0-9_-]+)/images/([^/]+)", path)
            if m:
                lib = self.lib()
                if self.user(lib) is None:
                    return self.error(401, "log in to view images")
                lid, name = m.groups()
                store = FeedbackStore(lib.data_dir)
                if (not lib.review_target(lid) or not IMAGE_NAME.fullmatch(name)
                        or not any(name in image_names(c) for c in store.load(lid)["comments"])):
                    return self.error(404, "no such image")
                try:
                    image = (store.attachments(lid).folder / name).read_bytes()
                except FileNotFoundError:
                    return self.error(404, "no such image")
                return self.send(200, image, "image/" + name.rsplit(".", 1)[1])
            if path in ("/guide", "/guide/cover"):
                lib = self.lib()
                file = lib.guide if path == "/guide" else lib.image_beside(lib.guide)
                return self.file_range(file) if file else self.error(404, "no guide")
            m = re.fullmatch(r"/media/([A-Za-z0-9_-]+)/cover", path)
            if m:
                lib = self.lib()
                ls = lib.lessons.get(m.group(1))
                cover = lib.cover_of(ls) if ls else None
                return self.file_range(cover) if cover else self.error(404, "no cover")
            m = re.fullmatch(r"/media/([A-Za-z0-9_-]+)", path)
            if m:
                lib = self.lib()
                ls = lib.lessons.get(m.group(1))
                video = lib.find_media(ls.video) if ls else None
                return self.file_range(video) if video else self.error(404, "no video")
            return self.error(404, "not found")
        except (BrokenPipeError, ConnectionResetError):
            return None
        except LookupError:
            return self.error(404, "not found")
        except Exception:  # pragma: no cover - the details go to the log only
            self.log_error("error on %s: %s", path, traceback.format_exc())
            return self.error(500, "server error")

    def do_POST(self) -> None:
        self.write("POST")

    def do_PATCH(self) -> None:
        self.write("PATCH")

    def do_DELETE(self) -> None:
        self.write("DELETE")

    def do_PUT(self) -> None:
        self.write("PUT")

    def session(self, path: str) -> None:
        if self.headers.get("X-ChatTutorial-Request") != "1":
            return self.error(403, "missing request header")
        shelf = self.shelf()
        if auth.mode(shelf.auth_config)["kind"] != "accounts" or self.read_only:
            return self.error(404, "no accounts here")
        if path == "/api/logout":
            self.sessions.end(auth.cookie_value(self.headers.get("Cookie")))
            return self.send_cookie({"ok": True}, f"{auth.COOKIE}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0")
        try:
            data = self.body()
        except ValueError as exc:
            return self.error(400, str(exc))
        name, password = str(data.get("name") or ""), str(data.get("password") or "")
        if not auth.Accounts(shelf.data_dir).verify(name, password):
            return self.error(401, "wrong name or password")
        token = self.sessions.new(name)
        return self.send_cookie({"user": name},
                                f"{auth.COOKIE}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={auth.SESSION_SECONDS}")

    def secure(self) -> bool:
        """Over HTTPS (behind a reverse proxy that sets X-Forwarded-Proto) the cookie is Secure."""
        return (self.headers.get("X-Forwarded-Proto") or "").lower() == "https" or self.secure_cookie

    def send_cookie(self, body: Any, cookie: str) -> None:
        if self.secure():
            cookie += "; Secure"
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(data)

    def write(self, method: str) -> None:
        self.cid = self._shelf = self._course = None
        path = unquote(urlparse(self.path).path)
        if method == "POST" and path in ("/api/login", "/api/logout"):
            return self.session(path)
        path = self.split(path)
        if not isinstance(self.course(), Library):
            return self.error(404, "not found")
        m = re.fullmatch(r"/api/lessons/([A-Za-z0-9_-]+)/(verdict|comments)(?:/([A-Za-z0-9_-]+))?", path)
        if m:
            return self.note(method, *m.groups())
        m = re.fullmatch(r"/api/lessons/([A-Za-z0-9_-]+)/feedback(?:/([A-Za-z0-9_-]+))?", path)
        if not m:
            return self.error(404, "not found")
        if self.headers.get("X-ChatTutorial-Request") != "1":
            return self.error(403, "missing request header")
        lib = self.lib()
        lid, cid = m.groups()
        ls = lib.review_target(lid)
        if ls is None:
            return self.error(404, "no such lesson")
        if not feedback_enabled(lib, self.read_only):
            return self.error(403, "feedback is read-only here")
        who = self.user(lib)
        if who is None:
            return self.error(401, "log in to edit")
        store = FeedbackStore(lib.data_dir)
        try:
            upload = self.headers.get("X-Review-Upload")
            if upload is not None:
                if not re.fullmatch(r"[0-9a-f]{32}", upload):
                    raise ValueError("invalid upload id")
                key = (who, lid, cid or "", upload)
                if method == "PUT":
                    self.parts.put(key, int(self.headers.get("X-Review-Part", "-1")), self.raw_body())
                    return self.send(200, {"ok": True})
                if method != ("PATCH" if cid else "POST"):
                    return self.error(405, "method not allowed")
                data = self.body(self.parts.take(key, int(self.headers.get("X-Review-Count", "0"))))
            else:
                data = self.body()
            images = data.pop("images", None)
            if len(json.dumps(data, ensure_ascii=False).encode()) > MAX_BODY:
                raise ValueError("body too large")
            if method == "POST" and not cid:
                video = lib.find_media(ls.video)
                cues = read_srt(lib.subtitles_of(ls)) if video else []
                cue = data.get("cue")
                cue = int(cue) if isinstance(cue, int) and 0 <= cue < len(cues) else None
                quote = cues[cue].text if cue is not None else ""
                with _feedback_lock:
                    c = store.add(lid, body=str(data.get("body") or ""), at=float(data.get("at") or 0), cue=cue,
                                  quote=quote, media=_mtime(video), who=who, images=images)
                return self.send(200, c)
            if method == "PATCH" and cid:
                with _feedback_lock:
                    c = store.update(lid, cid, body=data.get("body"), status=data.get("status"),
                                     reply=data.get("reply"), who=who, images=images)
                return self.send(200, c)
            if method == "DELETE" and cid:
                with _feedback_lock:
                    store.delete(lid, cid)
                return self.send(200, {"ok": True})
            return self.error(405, "method not allowed")
        except KeyError:
            return self.error(404, "no such comment")
        except (ValueError, TypeError) as exc:
            return self.error(400, str(exc))

    def note(self, method: str, lid: str, kind: str, cid: str | None) -> None:
        """Verdicts and local comments: same guards as feedback (request header, login, not read-only)."""
        if self.headers.get("X-ChatTutorial-Request") != "1":
            return self.error(403, "missing request header")
        lib = self.lib()
        ls = lib.review_target(lid) if kind == "verdict" else lib.lessons.get(lid)
        if ls is None:
            return self.error(404, "no such lesson")
        if not feedback_enabled(lib, self.read_only):
            return self.error(403, "read-only here")
        who = self.user(lib)
        if who is None:
            return self.error(401, "log in to edit")
        try:
            data = self.body()
            if kind == "verdict" and not cid and method in ("PUT", "POST"):
                video = lib.find_media(ls.video)
                media_version = _mtime(video)
                base_status = guide_base_status(lib) if lid == "_guide" else ls.status
                raw = Verdicts(lib.data_dir).set(lid, str(data.get("result") or ""), str(data.get("note") or ""),
                                                 who=who, media=media_version)
                verdict = verdict_info(raw, media_version)
                return self.send(200, {**verdict, "status": effective_status(base_status, verdict), "file_status": base_status})
            if kind == "verdict" and not cid and method == "DELETE":
                Verdicts(lib.data_dir).clear(lid)
                base_status = guide_base_status(lib) if lid == "_guide" else ls.status
                return self.send(200, {"ok": True, "status": base_status, "file_status": base_status, "verdict": None})
            if kind == "comments" and not cid and method == "POST":
                if lib.config.get("comments"):
                    return self.error(409, "comments go to the comment service")
                return self.send(200, Comments(lib.data_dir).add(lid, str(data.get("body") or ""), who=who))
            if kind == "comments" and cid and method == "DELETE":
                Comments(lib.data_dir).delete(lid, cid)
                return self.send(200, {"ok": True})
            return self.error(405, "method not allowed")
        except KeyError:
            return self.error(404, "no such comment")
        except (ValueError, TypeError) as exc:
            return self.error(400, str(exc))

    def static(self, rel: str) -> None:
        target = (STATIC / rel).resolve()
        if not target.is_relative_to(STATIC) or not target.is_file():
            return self.error(404, "not found")
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        if target.suffix == ".js":
            ctype = "text/javascript; charset=utf-8"
        self.send(200, target.read_bytes(), ctype)

    def file_range(self, file: Path) -> None:
        size = file.stat().st_size
        ctype = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        if file.suffix in (".js", ".mjs"):
            ctype = "text/javascript; charset=utf-8"
        elif ctype.startswith("text/"):
            ctype += "; charset=utf-8"
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                a = int(m.group(1))
                b = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else:
                a, b = max(0, size - int(m.group(2))), size - 1
            if a > b or a >= size:
                self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        else:
            a, b = 0, size - 1
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(b - a + 1))
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(file, "rb") as f:
            f.seek(a)
            left = b - a + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)


def make_server(root: str | Path, host: str = "127.0.0.1", port: int = 10387, media: list[str] | None = None,
                read_only: bool = False, quiet: bool = False) -> ThreadingHTTPServer:
    shelf = load_shelf(root)   # fail early on a missing or broken config
    for cid in shelf.courses:
        shelf.course(cid, media)
    handler = type("TutorialHandler", (Handler,), {"library_root": Path(root).resolve(), "media": list(media or []),
                                                   "read_only": read_only, "quiet": quiet,
                                                   "sessions": auth.Sessions(), "parts": ReviewParts()})
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server
