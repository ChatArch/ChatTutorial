"""``chattutorial check``: the library's format, the order of the course, and every lesson's media.

The lessons a lesson ``needs`` exist and come before it; a lesson of the main line needs only lessons of the main line.

For a lesson with a video: the file is in a media folder; its length matches ``duration`` (within ``tolerance``
seconds); the subtitles next to it can be read; chapters are in order and fall inside the video.
"""

from __future__ import annotations

from .library import Issue, Library, format_time
from .media import mp4_duration, read_srt


def check_course(lib: Library) -> list[Issue]:
    issues = []
    place = {lid: i for i, lid in enumerate(lib.reading_order())}
    for lesson in lib.lessons.values():
        where = f"lessons/{lesson.id}.md"
        if len(set(lesson.needs)) != len(lesson.needs):
            issues.append(Issue("error", where, "needs: repeated lesson"))
        for lid in dict.fromkeys(lesson.needs):
            other = lib.lessons.get(lid)
            if other is None:
                issues.append(Issue("error", where, f"needs unknown lesson {lid!r}"))
                continue
            if lid == lesson.id:
                issues.append(Issue("error", where, "needs itself"))
            elif lid in place and lesson.id in place and place[lid] > place[lesson.id]:
                issues.append(Issue("error", where, f"needs {lid!r}, which comes later"))
            if lesson.level == "core" and other.level != "core":
                issues.append(Issue("error", where, f"is on the main line but needs the advanced lesson {lid!r}"))
    if lib.config.get("guide") and lib.guide is None:
        issues.append(Issue("warning", "tutorial.yml", f"guide {str(lib.guide_config.get('file'))!r} not found in the media folders"))
    return issues


def check(lib: Library, tolerance: float = 0.5) -> list[Issue]:
    issues = list(lib.issues) + check_course(lib)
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
