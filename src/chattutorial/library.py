"""Create and discover Markdown tutorials without a separate catalog."""

from dataclasses import dataclass
from ipaddress import ip_address
from pathlib import Path
import re
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Tutorial:
    topic: str
    slug: str
    title: str
    video: str | None
    path: Path


_NAME = re.compile(r"[^\W_][\w-]*")
_VIDEO = re.compile(r"\[观看视频\]\((.+)\)")
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def _check_name(value: str) -> None:
    if not _NAME.fullmatch(value):
        raise ValueError("主题和教程标识须以中文、字母或数字开头，可包含连字符和下划线。")


def _public_host(host: str) -> bool:
    """Check address syntax and obvious local targets without resolving DNS."""
    try:
        address = ip_address(host)
    except ValueError:
        domain = host.encode("idna").decode("ascii").lower().rstrip(".")
        labels = domain.split(".")
        return (
            len(domain) <= 253
            and len(labels) >= 2
            and labels[-1] not in {"local", "localhost", "internal", "lan", "home"}
            and labels[-1][0].isalpha()
            and all(_LABEL.fullmatch(label) for label in labels)
        )
    return address.is_global and not address.is_multicast


def _check_video(video: str) -> None:
    parts = urlsplit(video)
    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
        or parts.username is not None
        or parts.port == 0
        or parts.netloc.endswith(":")
        or not video.isprintable()
        or re.search(r"[\s()<>\\]", video)
        or not _public_host(parts.hostname)
    ):
        raise ValueError("请使用不含凭据的公开 HTTP(S) 视频链接。")


def create_tutorial(
    root: Path, topic: str, slug: str, title: str, *, video: str | None = None
) -> Tutorial:
    """Create a new lesson and reserve its media directory for local footage."""
    _check_name(topic)
    _check_name(slug)
    if not title.strip() or not title.isprintable():
        raise ValueError("标题须为非空单行文本。")
    title = title.strip()
    if video is not None:
        _check_video(video)

    folder = root / topic / slug
    if root.is_symlink() or folder.parent.is_symlink():
        raise ValueError("教程根目录和主题目录不能是符号链接。")
    folder.mkdir(parents=True, exist_ok=False)
    media = folder / "media"
    media.mkdir()
    # Also protect raw footage when the CLI is used in a different Git repo.
    (media / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")
    path = folder / "README.md"
    link = f"[观看视频]({video})\n\n" if video else ""
    chapters = (
        "## 视频章节\n\n- 00:00 开场\n- 00:30 操作演示\n\n" if video else ""
    )
    with path.open("x", encoding="utf-8") as stream:
        stream.write(
            f"# {title}\n\n{link}"
            "## 学习目标\n\n学完这节课，你可以……\n\n"
            f"{chapters}"
            "## 图文步骤\n\n1. 准备材料。\n2. 跟着示例操作。\n3. 对照结果。\n\n"
            "## 练习\n\n换一个例子，独立完成并检查结果。\n"
        )
    return Tutorial(topic, slug, title, video, path)


def _folders(parent: Path) -> list[Path]:
    if not parent.exists():
        return []
    return sorted(
        child for child in parent.iterdir()
        if _NAME.fullmatch(child.name) and not child.is_symlink() and child.is_dir()
    )


def list_tutorials(root: Path, *, topic: str | None = None) -> list[Tutorial]:
    """Read current titles and optional video links, sorted by topic and slug."""
    if topic is not None:
        _check_name(topic)
    if root.is_symlink():
        raise ValueError("教程根目录不能是符号链接。")

    records = []
    for section in _folders(root):
        if topic is not None and section.name != topic:
            continue
        for folder in _folders(section):
            path = folder / "README.md"
            if path.is_symlink() or not path.is_file():
                continue
            with path.open(encoding="utf-8-sig") as stream:
                heading = stream.readline().rstrip()
                if not heading.startswith("# "):
                    continue
                video = None
                for line in stream:
                    if match := _VIDEO.fullmatch(line.strip()):
                        video = match[1]
                        try:
                            _check_video(video)
                        except ValueError as exc:
                            raise ValueError(f"{path} 中的观看视频链接格式错误。") from exc
                        break
            records.append(Tutorial(section.name, folder.name, heading[2:].strip(), video, path))
    return records
