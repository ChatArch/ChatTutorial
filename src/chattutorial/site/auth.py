"""Who may edit: the site is read-only until someone logs in.

Two ways, chosen by ``login`` in ``tutorial.yml``:

- default: accounts of the library itself, in ``<data dir>/users.json`` (PBKDF2 hashes; made with
  ``chattutorial user add``). Logging in sets an HttpOnly, SameSite=Strict session cookie; sessions live in the
  server's memory and end on logout or restart.
- ``login: {header: X-Remote-User, url: /auth/login, logout_url: /auth/logout}``: behind a login gateway that
  authenticates the reader and passes the user name in that header. Only for a server reachable through the gateway
  alone: the header is trusted as it is.
- ``login: false``: no login; everyone may edit (a single-person machine).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path
from typing import Any

COOKIE = "chattutorial_session"
ITERATIONS = 200_000
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")
EMAIL_RE = re.compile(r"[A-Za-z0-9_.+%-]{1,64}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
SESSION_SECONDS = 30 * 24 * 3600


def _hash(password: str, salt: bytes, iterations: int = ITERATIONS) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations).hex()


class Accounts:
    """``users.json``: ``{name: {salt, hash, iterations}}``."""

    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "users.json"

    def load(self) -> dict[str, dict[str, Any]]:
        if not self.path.is_file():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def save(self, users: dict[str, dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(users, indent=1) + "\n", encoding="utf-8")
        os.chmod(tmp, 0o600)
        tmp.replace(self.path)

    def set(self, name: str, password: str) -> None:
        if not (NAME_RE.fullmatch(name) or (len(name) <= 254 and EMAIL_RE.fullmatch(name))):
            raise ValueError("use an email address or 1–40 letters, digits, '.', '_' or '-'")
        if len(password) < 8:
            raise ValueError("a password has at least 8 characters")
        users = self.load()
        salt = secrets.token_bytes(16)
        users[name] = {"salt": salt.hex(), "hash": _hash(password, salt), "iterations": ITERATIONS}
        self.save(users)

    def remove(self, name: str) -> bool:
        users = self.load()
        if name not in users:
            return False
        del users[name]
        self.save(users)
        return True

    def verify(self, name: str, password: str) -> bool:
        u = self.load().get(name)
        if not u:
            _hash(password, b"0" * 16)          # same time as a real check
            return False
        return hmac.compare_digest(_hash(password, bytes.fromhex(u["salt"]), int(u.get("iterations") or ITERATIONS)), u["hash"])


class Sessions:
    def __init__(self) -> None:
        self._s: dict[str, tuple[str, float]] = {}
        self._lock = threading.Lock()

    def new(self, name: str) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._s[token] = (name, time.time() + SESSION_SECONDS)
        return token

    def user(self, token: str | None) -> str | None:
        if not token:
            return None
        with self._lock:
            item = self._s.get(token)
            if not item:
                return None
            if item[1] < time.time():
                del self._s[token]
                return None
            return item[0]

    def end(self, token: str | None) -> None:
        with self._lock:
            self._s.pop(token or "", None)


def mode(config: dict[str, Any]) -> dict[str, Any]:
    """``{"kind": "none" | "accounts" | "header", ...}`` from the config's ``login``."""
    v = config.get("login")
    if v is False:
        return {"kind": "none"}
    if isinstance(v, dict) and v.get("header"):
        return {"kind": "header", "header": str(v["header"]), "url": v.get("url"), "logout_url": v.get("logout_url")}
    return {"kind": "accounts"}


def cookie_value(cookie_header: str | None) -> str | None:
    for part in (cookie_header or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == COOKIE:
            return v
    return None
