#!/usr/bin/env python3
"""Check the lessons of a published tutorial site from the outside, as a visitor's browser sees them. Reads only.

  python3 site_check.py [BASE_URL] [--course ID] [--films DIR] [--min-cues 10]

BASE_URL defaults to $TUTORIAL_URL. --course checks one course of a site with several (its lessons under
/api/courses/<id>/ and /c/<id>/media/); without it, the default course. For every lesson with a video: the lesson's data
(length, caption rows, chapters, exercises), three byte ranges of the film (HTTP 206 and the total size), the cover, and
that no review data (status, date, feedback, verdict) is sent to a visitor who has not signed in. --films: the local
film library; each film's bytes at the three ranges are compared with a local file of the same size.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _env  # noqa: E402,F401  (reads film.env for TUTORIAL_URL)

PRIVATE = ("status", "date", "feedback", "verdict")


def get(url, headers=None, timeout=60):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "chattutorial-site-check", **(headers or {})}),
                                  timeout=timeout)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("base", nargs="?", default=os.environ.get("TUTORIAL_URL"))
    ap.add_argument("--course")
    ap.add_argument("--films")
    ap.add_argument("--min-cues", type=int, default=10)
    a = ap.parse_args(argv)
    if not a.base:
        raise SystemExit("give the site's address or set TUTORIAL_URL")
    base = a.base.rstrip("/")
    api = f"{base}/api/courses/{a.course}" if a.course else f"{base}/api"
    media = f"{base}/c/{a.course}/media" if a.course else f"{base}/media"
    local = {}
    if a.films:
        for p in Path(a.films).rglob("*.mp4"):
            local.setdefault(p.stat().st_size, []).append(p)
    site = json.load(get(f"{api}/site"))
    lessons = site.get("lessons") or {}
    have = sorted(k for k, v in lessons.items() if v.get("video"))
    leaks = sorted({f for v in lessons.values() for f in PRIVATE if v.get(f)})
    print(f"{api}: {len(lessons)} lessons, {len(have)} with video; review data sent without a login: {', '.join(leaks) or 'none'}")
    bad, total = [], 0
    for lid in have:
        try:
            d = json.load(get(f"{api}/lessons/{lid}"))
            r = get(f"{media}/{lid}", {"Range": "bytes=0-49999"})
            head = r.read()
            cr = r.headers.get("Content-Range", "")
            size = int(cr.rsplit("/", 1)[1]) if "/" in cr else 0
            total += size
            parts = [(0, head)] + [(at, get(f"{media}/{lid}", {"Range": f"bytes={at}-{at + 49999}"}).read())
                                   for at in (size // 2, max(0, size - 50000))]
            same = None
            if a.films:
                same = False
                for f in local.get(size, []):
                    with open(f, "rb") as h:
                        same = same or all((h.seek(at), h.read(len(data)))[1] == data for at, data in parts)
            cov = get(f"{media}/{lid}/cover")
            leak = [f for f in PRIVATE if d.get(f)]
            cues = len(d.get("cues") or [])
            ok = r.status == 206 and size > 0 and cov.status == 200 and cues >= a.min_cues and not leak and same is not False
            note = "" if same is None else " | same bytes as the local film" if same else " | DIFFERS FROM THE LOCAL FILM"
            print(f"{'ok ' if ok else 'BAD'} {lid:24s} {str(d.get('duration')):>7s} s | rows {cues:3d} | chapters "
                  f"{len(d.get('chapters') or [])} | exercises {len(d.get('exercises') or [])} | {size / 1e6:5.1f} MB | "
                  f"cover {cov.headers.get('Content-Type')}{note}{' | LEAK ' + str(leak) if leak else ''}")
            if not ok:
                bad.append(lid)
        except (urllib.error.URLError, KeyError, ValueError, OSError) as e:
            print(f"BAD {lid}: {e!r}")
            bad.append(lid)
    print(f"{len(have) - len(bad)} of {len(have)} films pass, {total / 1e6:.0f} MB; failing: {' '.join(bad) or 'none'}")
    return 1 if bad or leaks else 0


if __name__ == "__main__":
    sys.exit(main())
