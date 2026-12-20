"""Sentence feedback: comments pinned to one subtitle line of a lesson's video.

Stored per lesson in ``<data>/feedback/<lesson>.json``::

    {"lesson": "<id>", "comments": [{
        "id": "c1a2b3c4", "at": 48.9, "cue": 12, "quote": "<the line when the comment was written>",
        "body": "...", "status": "open" | "done", "created": "<iso>", "media": "<video mtime when written>",
        "replies": [{"who": "user" | "author" | ..., "body": "...", "at": "<iso>"}], "updated": "<iso>"}]}

A comment keeps the text of its line. After the video is re-rendered, ``place`` finds the line again by that text
(nearest to the old time when the text occurs more than once) and falls back to the old time when the line was
rewritten. ``import_reviews`` reads review files that use the same fields (``at``, ``quote``, ``body``, ``status``,
``replies``; ``filmTime`` is read as ``media``), where a quote may span several consecutive lines.
"""

from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .attachments import Attachments, image_names
from .media import Cue


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class FeedbackStore:
    def __init__(self, data_dir: str | Path):
        self.dir = Path(data_dir) / "feedback"

    def path(self, lesson: str) -> Path:
        return self.dir / f"{lesson}.json"

    def load(self, lesson: str) -> dict[str, Any]:
        p = self.path(lesson)
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8"))
        return {"lesson": lesson, "comments": []}

    def save(self, lesson: str, data: dict[str, Any]) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        p = self.path(lesson)
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        tmp.replace(p)

    def lessons(self) -> list[str]:
        return sorted(p.stem for p in self.dir.glob("*.json")) if self.dir.is_dir() else []

    def attachments(self, lesson: str) -> Attachments:
        return Attachments(self.dir / lesson)

    def _save_images(self, lesson: str, data: dict, entry: dict, images: list[str] | None) -> None:
        if images is None:
            return self.save(lesson, data)
        files = self.attachments(lesson)
        before = set(entry.get("images", []))
        files.replace(entry, images)
        after = set(entry["images"])
        try:
            self.save(lesson, data)
        except Exception:
            files.remove(after - before)
            raise
        files.remove(before - after)

    def add(self, lesson: str, *, body: str, at: float, cue: int | None = None, quote: str = "",
            media: str | None = None, who: str = "user",
            images: list[str] | None = None) -> dict[str, Any]:
        body = body.strip()
        if not body and not images:
            raise ValueError("empty comment")
        data = self.load(lesson)
        c = {"id": "c" + secrets.token_hex(4), "at": round(float(at), 2), "cue": cue, "quote": quote, "body": body,
             "status": "open", "created": now(), "media": media, "who": who, "replies": []}
        data["comments"].append(c)
        self._save_images(lesson, data, c, images)
        return c

    def update(self, lesson: str, cid: str, *, body: str | None = None, status: str | None = None,
               reply: str | None = None, who: str = "user",
               images: list[str] | None = None) -> dict[str, Any]:
        data = self.load(lesson)
        c = next((x for x in data["comments"] if x["id"] == cid), None)
        if c is None:
            raise KeyError(cid)
        entry = c
        if reply is not None:
            if not isinstance(reply, str) or not (reply.strip() or images):
                raise ValueError("empty reply")
            entry = {"who": who, "body": reply.strip(), "at": now()}
            c.setdefault("replies", []).append(entry)
        else:
            if body is not None:
                if not isinstance(body, str):
                    raise ValueError("invalid body")
                c["body"] = body.strip()
            if not c["body"] and not (c.get("images") if images is None else images):
                raise ValueError("empty comment")
        if status in ("open", "done"):
            c["status"] = status
        c["updated"] = now()
        self._save_images(lesson, data, entry, images)
        return c

    def delete(self, lesson: str, cid: str) -> None:
        data = self.load(lesson)
        removed = next((c for c in data["comments"] if c["id"] == cid), None)
        data["comments"] = [x for x in data["comments"] if x["id"] != cid]
        if removed is None:
            raise KeyError(cid)
        self.save(lesson, data)
        self.attachments(lesson).remove(image_names(removed))


def _cue_at(cues: list[Cue], t: float) -> int | None:
    k = None
    for c in cues:
        if c.start <= t + 0.05:
            k = c.index
        else:
            break
    return k


def place(comment: dict[str, Any], cues: list[Cue]) -> dict[str, Any]:
    """Where a comment belongs in the current subtitles: ``{"cue", "at", "found", "exact"}``.

    ``exact``: the quote still begins with (or is) that line. ``found`` without ``exact``: only part of the quote is
    still there (the sentence was edited). Neither: the quoted line is gone; the comment sits at its old time.
    """
    at = float(comment.get("at") or 0)
    quote = (comment.get("quote") or "").strip()
    if quote and cues:
        hits = [c for c in cues if c.text and (quote == c.text or quote.startswith(c.text) or c.text in quote)]
        exact = [c for c in hits if quote == c.text or quote.startswith(c.text)]
        pool = exact or hits
        if pool:
            best = min(pool, key=lambda c: abs(c.start - at))
            return {"cue": best.index, "at": best.start, "found": True, "exact": bool(exact)}
    return {"cue": _cue_at(cues, at), "at": at, "found": not quote, "exact": not quote}


def import_reviews(store: FeedbackStore, lesson: str, source: str | Path) -> tuple[int, int]:
    """Merge a review file into a lesson's feedback; comments already present (same id) are skipped.

    Returns ``(added, skipped)``.
    """
    raw = json.loads(Path(source).read_text(encoding="utf-8"))
    items = raw.get("comments", raw) if isinstance(raw, dict) else raw
    data = store.load(lesson)
    have = {c["id"] for c in data["comments"]}
    added = skipped = 0
    for it in items:
        cid = str(it.get("id") or "c" + secrets.token_hex(4))
        if cid in have or not str(it.get("body") or "").strip():
            skipped += 1
            continue
        data["comments"].append({
            "id": cid, "at": round(float(it.get("at") or 0), 2), "cue": None, "quote": str(it.get("quote") or ""),
            "body": str(it["body"]).strip(), "status": "done" if it.get("status") == "done" else "open",
            "created": it.get("created") or now(), "media": it.get("media") or it.get("filmTime"),
            "who": it.get("who") or "user",
            "replies": [{"who": str(r.get("who") or "user"), "body": str(r.get("body") or ""), "at": r.get("at") or ""}
                        for r in it.get("replies") or []],
            **({"updated": it["updated"]} if it.get("updated") else {}),
        })
        have.add(cid)
        added += 1
    store.save(lesson, data)
    return added, skipped
