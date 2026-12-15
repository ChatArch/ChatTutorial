# Python API

The interface for Markdown lessons is `chattutorial.library`. The site lives in the subpackage [`chattutorial.site`](#site). Each has a `library` module, and they read different formats.

## Markdown lessons

Import the functions from `chattutorial.library` and pass a `pathlib.Path` as the collection root.

| Object | Purpose | Result |
| --- | --- | --- |
| `create_tutorial(root, topic, slug, title, *, video=None)` | Create a lesson with an optional public video URL | `Tutorial` |
| `list_tutorials(root, *, topic=None)` | List every lesson or filter by exact topic | `list[Tutorial]` |
| `Tutorial` | Describe one lesson | Immutable record |

### Create a lesson and read the catalog

```python
from pathlib import Path
from chattutorial.library import create_tutorial, list_tutorials

root = Path("tutorials")
lesson = create_tutorial(root, "photo", "04-focus", "Focus on the rim of the cup")
print(lesson.path)

for item in list_tutorials(root, topic="photo"):
    print(item.title, item.path)
```

The first run creates `tutorials/photo/04-focus/README.md`. Call just `list_tutorials` on subsequent reads. A missing root or an unmatched topic returns an empty list.

### Read a lesson record

The `topic` and `slug` fields hold the topic and lesson folder names. The `title` comes from the first heading. The `video` field contains a URL string or `None`, and `path` is a `Path` pointing to the guide. After editing a file, read the catalog again to get updated records.

### Handle errors

- `FileExistsError` means the lesson folder already exists. Edit the guide or use a different slug.
- For `ValueError`, check the folder names, title, video URL and symbolic links.
- Other `OSError` exceptions can indicate a permissions issue or an unexpected folder layout.

## Tutorial site { #site }

```python
from chattutorial.site.check import check
from chattutorial.site.library import load

lib = load("my-tutorials")
for issue in check(lib):
    print(issue)
```

`load` reads a [library](library-format.md) with a `tutorial.yml`. These are the public objects of each module.

```text
chattutorial.site
├── library
│   ├── load(root=".", media=None) -> Library          problems in single files go to Library.issues
│   ├── Library: title, lang, data_dir, tag_groups, guide, topic_order(), reading_order(), sequence(), numbers(), find_media(name),
│   │            subtitles_of(lesson), cover_of(lesson), topics_of(id), status_labels()
│   ├── Lesson, Topic, Chapter, Exercise, Issue, TagGroup, LibraryError
│   ├── split_front_matter(text) -> (meta, body);  join_front_matter(meta, body) -> text
│   ├── parse_exercises(text) -> list[Exercise];  split_sources(body) -> (text, sources)
│   └── parse_time(value) -> float | None;  format_time(seconds) -> str
├── check.check(lib, tolerance=0.5) -> list[Issue]
├── media
│   ├── mp4_duration(path) -> float | None             reads moov/mvhd, no ffprobe needed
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
├── markdown.render(text) -> html                      a small Markdown subset; everything else escaped
├── server.make_server(root, host, port, media, read_only, quiet) -> ThreadingHTTPServer
└── scaffold.init(target, force=False) -> list[Path]   writes the example library
```
