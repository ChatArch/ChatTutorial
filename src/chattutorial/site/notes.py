"""Review verdicts and local comments, kept in the library's data folder next to the sentence feedback.

``<data>/verdicts.json``: ``{lesson: {"result": "pass" | "change", "note": "...", "at": "<iso>", "who": "...",
"media": "<video mtime then>"}}``: the latest manual review verdict per lesson (including ``_guide``). The lesson's
source Markdown stays untouched; the server derives the effective acceptance status from the current verdict and video
mtime so manual approvals immediately take effect and automatically drop back to review when a newer video lands.

``<data>/comments/<lesson>.json``: ``{"lesson": id, "comments": [{"id", "who", "body", "at"}]}``: a plain comment
thread per lesson, used when no ChatComment service is configured.
"""

from __future__ import annotations

import json
import secrets
import threading
from pathlib import Path
from typing import Any

from .feedback import now

RESULTS = ("pass", "change")
_lock = threading.Lock()
MAX_LEN = 4000


def _write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


class Verdicts:
    def __init__(self, data_dir: str | Path):
        self.path = Path(data_dir) / "verdicts.json"

    def all(self) -> dict[str, dict[str, Any]]:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}

    def get(self, lesson: str) -> dict[str, Any] | None:
        return self.all().get(lesson)

    def set(self, lesson: str, result: str, note: str = "", who: str = "user", media: str | None = None) -> dict[str, Any]:
        if result not in RESULTS:
            raise ValueError("result is pass or change")
        v = {"result": result, "note": str(note or "").strip()[:MAX_LEN], "at": now(), "who": who, "media": media}
        with _lock:
            data = self.all()
            data[lesson] = v
            _write(self.path, data)
        return v

    def clear(self, lesson: str) -> None:
        with _lock:
            data = self.all()
            if data.pop(lesson, None) is not None:
                _write(self.path, data)


class Comments:
    def __init__(self, data_dir: str | Path):
        self.dir = Path(data_dir) / "comments"

    def load(self, lesson: str) -> list[dict[str, Any]]:
        p = self.dir / f"{lesson}.json"
        return json.loads(p.read_text(encoding="utf-8"))["comments"] if p.is_file() else []

    def add(self, lesson: str, body: str, who: str = "user") -> dict[str, Any]:
        body = str(body or "").strip()
        if not body:
            raise ValueError("empty comment")
        c = {"id": "m" + secrets.token_hex(4), "who": who, "body": body[:MAX_LEN], "at": now()}
        with _lock:
            items = self.load(lesson) + [c]
            _write(self.dir / f"{lesson}.json", {"lesson": lesson, "comments": items})
        return c

    def delete(self, lesson: str, cid: str) -> None:
        with _lock:
            items = self.load(lesson)
            rest = [c for c in items if c["id"] != cid]
            if len(rest) == len(items):
                raise KeyError(cid)
            _write(self.dir / f"{lesson}.json", {"lesson": lesson, "comments": rest})
