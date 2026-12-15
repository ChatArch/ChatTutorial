"""Private images for sentence feedback. Keep the index small and never accept a path from clients."""

from __future__ import annotations

import base64
import binascii
import re
import secrets
from pathlib import Path

MAX_IMAGES = 4
MAX_BYTES = 1024 * 1024
IMAGE_NAME = re.compile(r"[0-9a-f]{32}\.(?:png|jpeg|webp)")


def decode_image(value: str) -> tuple[str, bytes]:
    header, _, payload = value.partition(",")
    match = re.fullmatch(r"data:image/(png|jpeg|webp);base64", header)
    if not match or len(payload) > 4 * ((MAX_BYTES + 2) // 3):
        raise ValueError("invalid or oversized image")
    try:
        data = base64.b64decode(payload, validate=True)
    except binascii.Error as exc:
        raise ValueError("invalid image encoding") from exc
    kind = match[1]
    if len(data) > MAX_BYTES or not (
        (kind == "png" and data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") and data.endswith(b"IEND\xae\x42\x60\x82"))
        or (kind == "jpeg" and data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"))
        or (kind == "webp" and data.startswith(b"RIFF") and data[8:16] in (b"WEBPVP8 ", b"WEBPVP8L", b"WEBPVP8X")
            and int.from_bytes(data[4:8], "little") == len(data) - 8)
    ):
        raise ValueError("invalid or oversized image")
    return kind, data


def image_names(comment: dict) -> set[str]:
    return {name for entry in [comment, *comment.get("replies", [])] for name in entry.get("images", [])}


class Attachments:
    def __init__(self, folder: Path):
        self.folder = folder

    def remove(self, names: set[str]) -> None:
        for name in names:
            if IMAGE_NAME.fullmatch(name):
                (self.folder / name).unlink(missing_ok=True)

    def replace(self, entry: dict, images: list[str]) -> None:
        """An edit may retain names from this entry only. Validate everything before writing."""
        if not isinstance(images, list) or len(images) > MAX_IMAGES:
            raise ValueError("expected up to four images")
        names = []
        uploads = {}
        for value in images:
            if not isinstance(value, str):
                raise ValueError("invalid image")
            if IMAGE_NAME.fullmatch(value) and value in entry.get("images", []):
                name = value
            else:
                kind, data = decode_image(value)
                name = f"{secrets.token_hex(16)}.{kind}"
                uploads[name] = data
            names.append(name)
        if uploads:
            self.folder.mkdir(parents=True, exist_ok=True)
            try:
                for name, data in uploads.items():
                    (self.folder / name).write_bytes(data)
            except OSError:
                self.remove(set(uploads))
                raise
        entry["images"] = names
