# Python 接口

图文教程的接口在 `chattutorial.library`，网站的接口在子包 [`chattutorial.site`](#site)。两者各有一个 `library` 模块，读的格式不同。

## 图文教程

从 `chattutorial.library` 导入函数，用 `pathlib.Path` 指定教程根目录。

| 对象 | 用途 | 返回值 |
| --- | --- | --- |
| `create_tutorial(root, topic, slug, title, *, video=None)` | 创建一课，可用 `video` 指定公开视频地址 | `Tutorial` |
| `list_tutorials(root, *, topic=None)` | 读取全部教程，或按主题精确筛选 | `list[Tutorial]` |
| `Tutorial` | 保存单课信息 | 只读记录 |

### 创建一课并读取清单

```python
from pathlib import Path
from chattutorial.library import create_tutorial, list_tutorials

root = Path("tutorials")
lesson = create_tutorial(root, "photo", "04-focus", "对焦在杯沿")
print(lesson.path)

for item in list_tutorials(root, topic="photo"):
    print(item.title, item.path)
```

首次运行会创建 `tutorials/photo/04-focus/README.md`。再次读取时只需调用 `list_tutorials`。目录不存在或筛选无匹配时，返回空列表。

### 读取单课信息

`topic` 和 `slug` 分别是主题目录名和教程目录名。`title` 是讲义首行的课名，`video` 是视频地址字符串或 `None`，`path` 是指向讲义的 `Path` 对象。编辑文件后，重新读取清单以获得新记录。

### 处理异常

- `FileExistsError` 表示目标目录已存在。编辑现有讲义，或给新课换一个目录名。
- `ValueError` 表示需要检查目录名、标题、视频地址或符号链接。
- 其他 `OSError` 可能与文件权限或目录结构有关。

## 教程网站 { #site }

```python
from chattutorial.site.check import check
from chattutorial.site.library import load

lib = load("my-tutorials")
for issue in check(lib):
    print(issue)
```

`load` 读取有 `tutorial.yml` 的[教程库](library-format.md)。各模块的公开对象如下。

```text
chattutorial.site
├── library
│   ├── load(root=".", media=None) -> Library          单个文件的问题进 Library.issues
│   ├── Library: title, lang, data_dir, tag_groups, guide, topic_order(), reading_order(), sequence(), numbers(), find_media(name),
│   │            subtitles_of(lesson), cover_of(lesson), topics_of(id), status_labels()
│   ├── Lesson, Topic, Chapter, Exercise, Issue, TagGroup, LibraryError
│   ├── split_front_matter(text) -> (meta, body);  join_front_matter(meta, body) -> text
│   ├── parse_exercises(text) -> list[Exercise];  split_sources(body) -> (text, sources)
│   └── parse_time(value) -> float | None;  format_time(seconds) -> str
├── check.check(lib, tolerance=0.5) -> list[Issue]
├── media
│   ├── mp4_duration(path) -> float | None             读 moov/mvhd，不需要 ffprobe
│   └── parse_srt(text) / read_srt(path) -> list[Cue]  Cue: index, start, end, text, extra
├── feedback
│   ├── FeedbackStore(data_dir): load, save, add, update, delete, lessons
│   ├── place(comment, cues) -> {cue, at, found, exact}
│   └── import_reviews(store, lesson, file) -> (added, skipped)
├── notes
│   ├── Verdicts(data_dir): set, get, clear
│   └── Comments(data_dir): load, add, delete
├── auth
│   ├── Accounts(data_dir): set, verify, remove
│   └── Sessions;  mode(config)
├── markdown.render(text) -> html                      小的 Markdown 子集，转义其余一切
├── server.make_server(root, host, port, media, read_only, quiet) -> ThreadingHTTPServer
└── scaffold.init(target, force=False) -> list[Path]   写出示例库
```
