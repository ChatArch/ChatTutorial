"""Shared setup for the film scripts: machine-specific values come from the environment, never from this repository.

Values are read from environment variables. A file of KEY=VALUE lines outside the repository can hold them; it is read
from $FILM_ENV, or from ~/.config/chattutorial/film.env when FILM_ENV is not set. A variable already set in the
environment wins over the file. See film.env.example for the names.
"""
from __future__ import annotations

import os
import shlex
import shutil
from pathlib import Path


def load_env_file() -> Path | None:
    """Read KEY=VALUE lines (``export`` and quotes allowed, ``#`` comments) into os.environ without overriding."""
    path = Path(os.environ.get("FILM_ENV") or Path.home() / ".config/chattutorial/film.env").expanduser()
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):]
        key, value = line.split("=", 1)
        key = key.strip()
        try:
            parts = shlex.split(value, comments=True, posix=True)
            value = parts[0] if len(parts) == 1 else value.strip()
        except ValueError:
            value = value.strip()
        os.environ.setdefault(key, os.path.expanduser(value))
    return path


load_env_file()


def ffmpeg() -> str:
    """The ffmpeg binary: $FFMPEG, ffmpeg on PATH, or the one bundled with imageio-ffmpeg."""
    if os.environ.get("FFMPEG"):
        return os.environ["FFMPEG"]
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg not found: set FFMPEG (see skills/scripts/film.env.example)")


def need(name: str, hint: str = "") -> str:
    """A required environment variable, or a clear stop."""
    value = os.environ.get(name)
    if not value:
        raise SystemExit(f"set {name}" + (f": {hint}" if hint else "") + " (see skills/scripts/film.env.example)")
    return value
