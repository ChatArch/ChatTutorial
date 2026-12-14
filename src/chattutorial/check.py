"""``chattutorial check``: the library's format plus every lesson's media.

For a lesson with a video: the file is in a media folder; its length matches ``duration`` (within ``tolerance``
seconds); the subtitles next to it can be read; chapters are in order and fall inside the video.
"""

from __future__ import annotations

from chattutorial.library import Issue, Library, format_time
from chattutorial.media import mp4_duration, read_srt


def check(lib: Library, tolerance: float = 0.5) -> list[Issue]:
    issues = list(lib.issues)
    for lesson in lib.lessons.values():
        where = f"lessons/{lesson.id}.md"
        if not lesson.video:
            if lesson.status in ("accepted", "review"):
                issues.append(Issue("error", where, f"status {lesson.status} needs a video"))
            continue
        video = lib.find_media(lesson.video)
        if video is None:
            level = "error" if lesson.status in ("accepted", "review") else "warning"
            issues.append(Issue(level, where, f"video {lesson.video!r} not found in the media folders"))
            continue
        length = mp4_duration(video) if video.suffix.lower() in (".mp4", ".m4v", ".mov") else None
        if lesson.duration is None:
            issues.append(Issue("warning", where, "no duration"))
        elif length is not None and abs(length - lesson.duration) > tolerance:
            issues.append(Issue("error", where, f"duration {format_time(lesson.duration)} but the video is {length:.1f} s"))
        end = length or lesson.duration
        srt = lib.subtitles_of(lesson)
        if srt is None:
            issues.append(Issue("warning", where, "no subtitles next to the video (no sentence list)"))
        else:
            try:
                cues = read_srt(srt)
            except (OSError, UnicodeDecodeError) as exc:
                issues.append(Issue("error", where, f"subtitles: {exc}"))
                cues = []
            if srt and not cues:
                issues.append(Issue("error", where, "subtitles have no cues"))
            if end and cues and cues[-1].end > end + tolerance:
                issues.append(Issue("error", where, f"subtitles run past the video ({cues[-1].end:.1f} s > {end:.1f} s)"))
        last = -1.0
        for ch in lesson.chapters:
            if ch.at < last:
                issues.append(Issue("error", where, f"chapter {ch.title!r} is out of order"))
            if end and ch.at >= end:
                issues.append(Issue("error", where, f"chapter {ch.title!r} at {format_time(ch.at)} is past the end"))
            last = ch.at
    return issues
