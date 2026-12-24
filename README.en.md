# ChatTutorial

Organize original written and video tutorials by topic. Each lesson has a Markdown guide with steps, illustrations, optional video timestamps and exercises. The CLI reads titles and video links from the guides.

[Chinese](README.md) · [Documentation](https://arch.gh.wzhecnu.cn/ChatTutorial/en/) · [PyPI](https://pypi.org/project/ChatTutorial/)

ChatTutorial works in two ways. You can use either one on its own.

| Goal | Commands | Where tutorials live |
| --- | --- | --- |
| Markdown lessons, one folder each | `new`, `list` | `tutorials/<topic>/<lesson>/README.md` |
| A site for watching videos and commenting on single sentences | `init`, `check`, `serve`, `feedback`, `user` | A library with a `tutorial.yml` |

## Write two photography lessons

Use Python 3.10 or newer. Run these commands in the directory where you want to store your collection.

![ChatTutorial creates two photography lessons and lists their titles and Markdown paths](docs/assets/examples/photo-lessons-en.gif)

```bash
python -m pip install ChatTutorial
chattutorial new photo 01-light --title 'Window light'
chattutorial new photo 02-angle --title 'Camera angles'
chattutorial list --topic photo
```

Edit `tutorials/photo/01-light/README.md`. The Chinese template can be rewritten in any language. Keep the title on the first line after `# `. The next listing picks up edits automatically. Existing lessons are never overwritten.

## Add a video

Replace the example URL with a public video link. The new guide includes a link and space for chapter timestamps.

```bash
chattutorial new photo 03-color --title "Working with color" --video https://example.org/watch/color
chattutorial list --json
```

Put shareable illustrations in an `images/` folder next to the guide. Keep raw footage and editing projects in the lesson’s `media/` directory, which includes a Git ignore rule. ChatTutorial keeps files local and does not upload or back up videos. Check staged files and links before sharing. Pass `--root drafts` to both commands to keep a separate draft collection.

## Build a tutorial site

```bash
chattutorial init my-tutorials          # an example library
chattutorial check -L my-tutorials      # format, video files, durations, chapters
chattutorial serve -L my-tutorials      # http://127.0.0.1:10387/
```

A library is a folder. `tutorial.yml` sets the site title, topic order, tags and media folders, `topics/*.md` holds the topics and `lessons/*.md` the lessons. Videos and their `.srt` subtitles (same name) live in a media folder outside Git. This format is separate from the `tutorials/` folders above, and neither reads the other.

- **Several courses**: when `site.yml` lists several courses, the home page lists them and each has its own contents and pages. A course is a set of lessons with films, or a book in chapters (`kind: book`), in one language or two.
- **Course**: the course page introduces the course and lists the syllabus by unit. Lessons have numbers, lengths, an advanced mark and prerequisites, and finished ones are ticked.
- **Watch**: a lesson page has a player, chapters and a clickable transcript, then the text, exercises and the next lesson.
- **Introduction**: sign in and open the introduction from the top of Review or the course contents.
- **Feedback**: sign in and press M during playback or click + beside a sentence. Add text, choose images or paste screenshots. Edit, reply or mark the comment done. They are found again by that line after the video is re-cut.
- **Verdicts and comments**: each lesson can be marked as passed or needing changes, and can take comments. A ChatComment service can handle the comments instead.
- **Login**: the site is read-only until someone logs in. Create accounts with `chattutorial user add`, or use a login gateway.

The [library format](https://arch.gh.wzhecnu.cn/ChatTutorial/en/library-format/) lists every field.

## Skills for making explainer films

[`skills/`](skills/README.md) describes the whole path from a topic to a lesson on the site, for agents and for people: a script written as a teacher explaining, checked by a weak model before anything is drawn; pictures made for the film; the voice and a check by two speech recognisers; rendering and frame sheets; captions and loudness; review comments; publishing a lesson and a course. [`skills/lessons-learned.md`](skills/lessons-learned.md) lists the rules with their reasons, and [`skills/scripts/`](skills/scripts/README.md) holds the scripts, which read machine-specific values from a file outside the repository. The skills are written in Chinese.

[CLI guide](https://arch.gh.wzhecnu.cn/ChatTutorial/en/cli-tree/) · [Media guide](https://arch.gh.wzhecnu.cn/ChatTutorial/en/capability-map/#video) · [Python API](https://arch.gh.wzhecnu.cn/ChatTutorial/en/interface-tree/)
