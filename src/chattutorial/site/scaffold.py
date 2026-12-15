"""``chattutorial init``: a small example library to start from."""

from __future__ import annotations

from pathlib import Path

FILES = {
    "tutorial.yml": """\
title: 示例教程
subtitle: 用 Markdown 管理的视频教程
intro: |
  这是 `chattutorial init` 生成的示例库。每一课是 `lessons/` 里的一个 Markdown 文件，
  专题在 `topics/`，本文件定站名、专题顺序和媒体目录。
lang: zh
sections:
- title: 需要什么基础
  text: 会写一点 Markdown。
topics: [basics, practice]
media: [media]
# comments: {api: https://comments.example.org, site: example-tutorials}
# feedback: false        # set to false to make sentence feedback read-only
""",
    "topics/basics.md": """\
---
title: 入门
title_en: Basics
summary: 先认识教程库的样子。
lessons: [welcome, layout]
---
""",
    "topics/practice.md": """\
---
title: 练习
title_en: Practice
summary: 一课可以同时出现在几个单元里。
lessons: [first-video, layout]
---
""",
    "lessons/welcome.md": """\
---
title: 欢迎
title_en: Welcome
video: welcome.mp4
duration: '1:30'
status: making
date: '2026-01-01'
summary: 把 welcome.mp4 和同名的 welcome.srt 放进 media/，这一课就能播放。
chapters:
- {at: '0:00', title: 开头}
- {at: '0:45', title: 小结}
links:
- {title: 示例链接, url: 'https://example.org/'}
---
正文用 Markdown 写，**加粗**、`代码` 和 [链接](https://example.org/) 都可以。
""",
    "lessons/layout.md": """\
---
title: 教程库的结构
title_en: How a library is laid out
status: planned
summary: 还没开工的课只需要标题和状态。
---
""",
    "lessons/first-video.md": """\
---
title: 第一支视频
title_en: The first video
status: planned
needs: [welcome]
---
""",
    "exercises/welcome.md": """\
## 第 1 题

这一课的正文写在哪个文件里？

### 答案

`lessons/welcome.md`，front matter 下面的部分。
""",
    "media/README.md": "Put lesson videos (and their .srt subtitles, same name) here. Videos are not meant for git.\n",
    ".gitignore": "tutorial.local.yml\n.chattutorial/\nmedia/*.mp4\nmedia/*.srt\n",
}


def init(target: str | Path, force: bool = False) -> list[Path]:
    root = Path(target)
    if (root / "tutorial.yml").exists() and not force:
        raise FileExistsError(f"{root / 'tutorial.yml'} exists")
    written = []
    for rel, text in FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        written.append(p)
    return written
