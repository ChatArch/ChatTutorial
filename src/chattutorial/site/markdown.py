"""A small Markdown subset to HTML, enough for lesson and topic text.

Supported: ``#``–``####`` headings, paragraphs, ``-``/``*`` and ``1.`` lists, ``>`` quotes, fenced code, ``**bold**``,
``*italic*``, ``` `code` ```, ``[text](url)``, and Pandoc's ``x^2^`` and ``a~i~`` (no spaces inside). Everything else is escaped text. Links are limited to http(s),
relative paths and in-page anchors.
"""

from __future__ import annotations

import html
import re

_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_SAFE_URL = re.compile(r"^(https?://|/|#|\./|\.\./|[A-Za-z0-9_-]+(?:[/.#][^\s]*)?$)")


def _inline(text: str) -> str:
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append(f"<code>{html.escape(part[1:-1])}</code>")
            continue
        s = html.escape(part, quote=False)

        def link(m: re.Match[str]) -> str:
            url = html.unescape(m.group(2))
            if not _SAFE_URL.match(url):
                return m.group(0)
            ext = ' rel="noopener" target="_blank"' if url.startswith("http") else ""
            href = html.escape(url).replace("^", "&#94;").replace("~", "&#126;")      # not superscript or subscript marks
            return f'<a href="{href}"{ext}>{m.group(1)}</a>'

        s = _LINK.sub(link, s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", s)
        s = re.sub(r"\^([^\s^]+)\^", r"<sup>\1</sup>", s)
        s = re.sub(r"(?<!~)~([^\s~]+)~(?!~)", r"<sub>\1</sub>", s)
        out.append(s)
    return "".join(out)


def render(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    para: list[str] = []
    i = 0

    def flush() -> None:
        if para:
            out.append(f"<p>{_inline(' '.join(x.strip() for x in para))}</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            flush()
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(lines[i + 1:j]))}</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            flush()
            n = len(m.group(1)) + 1
            out.append(f"<h{n}>{_inline(m.group(2).strip())}</h{n}>")
            i += 1
            continue
        if re.match(r"^\s*([-*]|\d+\.)\s+", line):
            flush()
            ordered = bool(re.match(r"^\s*\d+\.", line))
            items = []
            while i < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i]))
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        if line.startswith(">"):
            flush()
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(lines[i][1:].strip())
                i += 1
            out.append(f"<blockquote>{render(chr(10).join(quote))}</blockquote>")
            continue
        if not line.strip():
            flush()
        else:
            para.append(line)
        i += 1
    flush()
    return "\n".join(out)
