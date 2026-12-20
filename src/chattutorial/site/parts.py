"""Short-lived, bounded buffers for review submissions behind small proxy body limits."""

from __future__ import annotations

import threading
import time

MAX_PART = 64 * 1024
MAX_SUBMISSION = 6 * 1024 * 1024
Key = tuple[str, str, str, str]  # reviewer, lesson, comment (or ""), random upload id


class ReviewParts:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pending: dict[Key, tuple[float, dict[int, bytes]]] = {}

    def _expire(self) -> None:
        now = time.monotonic()
        for key, (expiry, _) in list(self._pending.items()):
            if expiry <= now:
                del self._pending[key]

    def put(self, key: Key, index: int, data: bytes) -> None:
        if not 0 <= index < 128 or not 0 < len(data) <= MAX_PART:
            raise ValueError("invalid upload part")
        with self._lock:
            self._expire()
            if key not in self._pending and len(self._pending) >= 8:
                raise ValueError("too many pending uploads")
            _, pieces = self._pending.get(key, (0, {}))
            if index in pieces and pieces[index] != data:
                raise ValueError("upload part already exists")
            if index not in pieces and sum(map(len, pieces.values())) + len(data) > MAX_SUBMISSION:
                raise ValueError("submission too large")
            pieces[index] = data
            self._pending[key] = time.monotonic() + 180, pieces

    def take(self, key: Key, count: int) -> bytes:
        with self._lock:
            self._expire()
            _, pieces = self._pending.pop(key, (0, {}))
        if not pieces or count != len(pieces) or set(pieces) != set(range(count)):
            raise ValueError("incomplete submission")
        return b"".join(pieces[i] for i in range(count))
