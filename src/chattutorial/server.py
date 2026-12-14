"""``chattutorial serve``: the tutorial site, served from a library folder with the standard library only.

Routes::

    GET  /                                   the site (a single page; routes after #)
    GET  /static/<file>                      the site's scripts, styles and the comment widget
    GET  /api/site                           title, topics, every lesson (catalog data)
    GET  /api/lessons/<id>                   one lesson: text, chapters, links, sentences, feedback, neighbours
    POST /api/lessons/<id>/feedback          {at, cue, body} -> new comment
    PATCH/DELETE /api/lessons/<id>/feedback/<comment id>   {body?, status?, reply?}
    GET  /media/<id>                         the lesson's video (HTTP range requests)
    GET  /media/<id>/cover                   the lesson's cover image

The library is read again on every request, so edited or imported lessons appear on reload. Feedback writes are
refused when the config sets ``feedback: false`` or the server runs with ``read_only``.
"""

from __future__ import annotations

import json
import mimetypes
import re
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from chattutorial import __version__
from chattutorial.feedback import FeedbackStore, place
from chattutorial.library import Library, load
from chattutorial.markdown import render
from chattutorial.media import read_srt

STATIC = Path(__file__).resolve().parent / "static"
MAX_BODY = 64 * 1024


def _mtime(path: Path | None) -> str | None:
    if not path:
        return None
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def lesson_summary(lib: Library, lid: str, store: FeedbackStore | None = None) -> dict[str, Any]:
    ls = lib.lessons[lid]
    comments = (store or FeedbackStore(lib.data_dir)).load(lid)["comments"]
    cover = lib.cover_of(ls)
    return {"id": ls.id, "title": ls.title, "title_en": ls.title_en, "status": ls.status, "duration": ls.duration,
            "date": ls.date, "summary": ls.summary, "video": bool(ls.video and lib.find_media(ls.video)),
            "cover": _mtime(cover), "tags": ls.tags,
            "feedback": {"total": len(comments), "open": sum(1 for c in comments if c.get("status") == "open")},
            "topics": [t.id for t in lib.topics_of(lid)]}


def site_data(lib: Library, read_only: bool = False) -> dict[str, Any]:
    comments = lib.config.get("comments")
    store = FeedbackStore(lib.data_dir)
    return {
        "title": lib.title, "subtitle": str(lib.config.get("subtitle") or ""),
        "intro": render(str(lib.config.get("intro") or "")), "lang": lib.lang,
        "statuses": lib.status_labels(), "start": lib.config.get("start") or (lib.sequence() or [None])[0],
        "topics": [{"id": t.id, "title": t.title, "title_en": t.title_en, "intro": render(t.body.strip()),
                    "lessons": t.lessons} for t in lib.topic_order()],
        "lessons": {lid: lesson_summary(lib, lid, store) for lid in lib.lessons},
        "tags": [{"id": g.id, "label": g.label, "primary": g.primary,
                  "values": [{"id": k, "label": v, "note": g.notes.get(k, "")} for k, v in g.values.items()]}
                 for g in lib.tag_groups.values()],
        "sequence": lib.sequence(),
        "feedback": feedback_enabled(lib, read_only),
        "comments": {"api": str(comments["api"]), "site": str(comments["site"])} if isinstance(comments, dict) and comments.get("api") and comments.get("site") else None,
        "version": __version__,
    }


def feedback_enabled(lib: Library, read_only: bool) -> bool:
    return not read_only and lib.config.get("feedback", True) is not False


def lesson_data(lib: Library, lid: str) -> dict[str, Any]:
    ls = lib.lessons[lid]
    video = lib.find_media(ls.video)
    cues = read_srt(lib.subtitles_of(ls)) if video else []
    seq = lib.sequence()
    k = seq.index(lid) if lid in seq else -1
    comments = []
    media_version = _mtime(video)
    for c in FeedbackStore(lib.data_dir).load(lid)["comments"]:
        pos = place(c, cues)
        comments.append({**c, "place": pos, "old": bool(c.get("media")) and c.get("media") != media_version})
    return {
        **lesson_summary(lib, lid),
        "body": render(ls.body.strip()),
        "chapters": [{"at": ch.at, "title": ch.title} for ch in ls.chapters],
        "links": ls.links,
        "cues": [{"i": c.index, "start": c.start, "end": c.end, "text": c.text, "extra": c.extra} for c in cues],
        "media": media_version,
        "comments": comments,
        "prev": seq[k - 1] if k > 0 else None,
        "next": seq[k + 1] if 0 <= k < len(seq) - 1 else None,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = f"ChatTutorial/{__version__}"
    library_root: Path
    media: list[str] = []
    read_only = False
    quiet = False

    def log_message(self, fmt: str, *args: Any) -> None:   # noqa: D401 - keep the console readable
        if not self.quiet:
            super().log_message(fmt, *args)

    # -------------------------------------------------------------- helpers
    def lib(self) -> Library:
        return load(self.library_root, media=self.media)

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

    def body(self) -> dict[str, Any]:
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ValueError("body too large")
        raw = self.rfile.read(n) if n else b"{}"
        data = json.loads(raw or b"{}")
        if not isinstance(data, dict):
            raise ValueError("body must be an object")
        return data

    # -------------------------------------------------------------- routes
    def do_HEAD(self) -> None:
        self.do_GET()

    def do_GET(self) -> None:
        path = unquote(urlparse(self.path).path)
        try:
            if path in ("/", "/index.html"):
                return self.static("index.html")
            if path.startswith("/static/"):
                return self.static(path[len("/static/"):])
            if path == "/api/site":
                return self.send(200, site_data(self.lib(), self.read_only))
            m = re.fullmatch(r"/api/lessons/([A-Za-z0-9_-]+)", path)
            if m:
                lib = self.lib()
                if m.group(1) not in lib.lessons:
                    return self.error(404, "no such lesson")
                return self.send(200, lesson_data(lib, m.group(1)))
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
        except Exception as exc:  # pragma: no cover - reported to the client
            return self.error(500, str(exc))

    def do_POST(self) -> None:
        self.write("POST")

    def do_PATCH(self) -> None:
        self.write("PATCH")

    def do_DELETE(self) -> None:
        self.write("DELETE")

    def write(self, method: str) -> None:
        path = unquote(urlparse(self.path).path)
        m = re.fullmatch(r"/api/lessons/([A-Za-z0-9_-]+)/feedback(?:/([A-Za-z0-9_-]+))?", path)
        if not m:
            return self.error(404, "not found")
        if self.headers.get("X-ChatTutorial-Request") != "1":
            return self.error(403, "missing request header")
        lib = self.lib()
        lid, cid = m.groups()
        if lid not in lib.lessons:
            return self.error(404, "no such lesson")
        if not feedback_enabled(lib, self.read_only):
            return self.error(403, "feedback is read-only here")
        store = FeedbackStore(lib.data_dir)
        try:
            data = self.body()
            if method == "POST" and not cid:
                ls = lib.lessons[lid]
                video = lib.find_media(ls.video)
                cues = read_srt(lib.subtitles_of(ls)) if video else []
                cue = data.get("cue")
                cue = int(cue) if isinstance(cue, int) and 0 <= cue < len(cues) else None
                quote = cues[cue].text if cue is not None else ""
                c = store.add(lid, body=str(data.get("body") or ""), at=float(data.get("at") or 0), cue=cue,
                              quote=quote, media=_mtime(video))
                return self.send(200, c)
            if method == "PATCH" and cid:
                c = store.update(lid, cid, body=data.get("body"), status=data.get("status"), reply=data.get("reply"))
                return self.send(200, c)
            if method == "DELETE" and cid:
                store.delete(lid, cid)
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
    load(root, media=media)   # fail early on a missing or broken config
    handler = type("TutorialHandler", (Handler,), {"library_root": Path(root).resolve(), "media": list(media or []),
                                                   "read_only": read_only, "quiet": quiet})
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server
