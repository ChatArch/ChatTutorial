# Python API

```text
chattutorial
├── __version__
├── library
│   ├── load(root=".", media=None) -> Library          problems in single files go to Library.issues
│   ├── Library: title, lang, data_dir, topic_order(), sequence(), find_media(name), subtitles_of(lesson), topics_of(id), status_labels()
│   ├── Library.cover_of(lesson), Library.tag_groups
├── chattutorial.notes: Verdicts(data_dir).set/get/clear, Comments(data_dir).load/add/delete
├── chattutorial.auth: Accounts(data_dir).set/verify/remove, Sessions, mode(config)
│   ├── Lesson, Topic, Chapter, Issue, TagGroup
│   ├── split_front_matter(text) -> (meta, body);  join_front_matter(meta, body) -> text
│   └── parse_time(value) -> float | None;  format_time(seconds) -> str
├── check.check(lib, tolerance=0.5) -> list[Issue]
├── media
│   ├── mp4_duration(path) -> float | None             reads moov/mvhd, no ffprobe needed
│   └── parse_srt(text) / read_srt(path) -> list[Cue]  Cue: index, start, end, text, extra
├── feedback
│   ├── FeedbackStore(data_dir): load, save, add, update, delete, lessons
│   ├── place(comment, cues) -> {cue, at, found, exact}
│   └── import_reviews(store, lesson, file) -> (added, skipped)
├── markdown.render(text) -> html                    a small Markdown subset; everything else escaped
├── server.make_server(root, host, port, media, read_only, quiet) -> ThreadingHTTPServer
└── scaffold.init(target, force=False) -> list[Path]
```
