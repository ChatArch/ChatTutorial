#!/usr/bin/env python3
"""The real text of a repository, as JSON a slide can draw: a browsing window that shows the actual files instead of
a paraphrase of them.

  python3 repo_snapshot.py REPO OUT.json [--rev HEAD] [--ls PATH …] [--md PATH[:LIMIT] …] [--text PATH …]

  --ls notes            the entries of a folder (folders end with /), from git, so a sparse or blob-less clone works
  --md README.md:9      a Markdown file as blocks: h1–h3, p, li, quote, row (table cells); LIMIT keeps the first blocks
  --text src/Main.lean  a file's text as it is (code)

Files are read from git at --rev (default HEAD), not from the working tree: the film then quotes one fixed commit,
which goes on the end card. Inline Markdown becomes small HTML (<b>, <i>, <code>, <u> for a link's text, <sub>/<sup>
kept); everything else is escaped. Output: {"repo", "rev", "commit", "ls": {path: [...]}, "md": {path: [blocks]},
"text": {path: "..."}}.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout


def inline(s: str) -> str:
    s = s.replace("&", "&amp;")
    s = re.sub(r"<(?!/?su[bp]>)", "&lt;", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![A-Za-z*])\*(?!\s)(.+?)(?<!\s)\*(?![A-Za-z0-9])", r"<i>\1</i>", s)
    s = re.sub(r"\[((?:[^\[\]]|\[[^\]]*\])+)\]\([^)]+\)", r"<u>\1</u>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def blocks(text: str, limit: int | None = None) -> list[dict]:
    out, para = [], []

    def flush():
        if para:
            out.append({"k": "p", "html": inline(" ".join(para))})
            para.clear()

    fence = False
    for line in text.splitlines():
        if line.startswith("```"):
            flush()
            fence = not fence
            continue
        if fence:
            continue
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if m:
            flush()
            out.append({"k": "h" + str(len(m[1])), "html": inline(m[2])})
        elif line.startswith("|"):
            flush()
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.match(r"^:?-+:?$", c) for c in cells if c):
                out.append({"k": "row", "cells": [inline(c) for c in cells]})
        elif line.startswith("> "):
            flush()
            out.append({"k": "quote", "html": inline(line[2:])})
        elif re.match(r"^\s*[-*] ", line):
            flush()
            out.append({"k": "li", "html": inline(re.sub(r"^\s*[-*] ", "", line))})
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
        if limit and len(out) >= limit:
            break
    flush()
    return out[:limit] if limit else out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("repo")
    ap.add_argument("out")
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--ls", action="append", default=[])
    ap.add_argument("--md", action="append", default=[])
    ap.add_argument("--text", action="append", default=[])
    a = ap.parse_args(argv)
    commit = git(a.repo, "rev-parse", "--short", a.rev).strip()
    data = {"repo": Path(a.repo).resolve().name, "rev": a.rev, "commit": commit, "ls": {}, "md": {}, "text": {}}
    for p in a.ls:
        spec = f"{a.rev}:{p.strip('/')}" if p.strip("/") not in ("", ".") else a.rev
        rows = git(a.repo, "ls-tree", spec).splitlines()
        data["ls"][p] = [r.split("\t", 1)[1] + ("/" if r.split()[1] == "tree" else "") for r in rows]
    for spec in a.md:
        path, _, limit = spec.partition(":")
        data["md"][path] = blocks(git(a.repo, "show", f"{a.rev}:{path}"), int(limit) if limit else None)
    for path in a.text:
        data["text"][path] = git(a.repo, "show", f"{a.rev}:{path}")
    Path(a.out).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{a.out}: commit {commit}; {len(data['ls'])} folders, {len(data['md'])} Markdown files, {len(data['text'])} texts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
