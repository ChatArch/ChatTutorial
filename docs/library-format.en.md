# Library format

A tutorial library is a folder:

```text
tutorial.yml          course title, course page text, language, unit order, media folders, comment service, status names
tutorial.local.yml    optional local overrides (not in git), replacing top-level keys of tutorial.yml
topics/<id>.md        one unit
lessons/<id>.md       one lesson
exercises/<id>.md     optional, the lesson's exercises
.chattutorial/        feedback data (not in git); `data:` moves it elsewhere
```

An id is the file name without `.md`: letters, digits, `-` and `_`.

## tutorial.yml

```yaml
title: Example tutorials
subtitle: One line under the title
intro: |
  A sentence or two under the course title, in Markdown.
lang: en                 # zh or en: the interface language
start: welcome           # the lesson behind the "Start lesson 1" button; default: the first lesson with a video
guide: {file: guide.mp4, title: Watch this first}   # optional introduction film and its heading (a plain file name works too); looked up in the media folders, shown once the file is there
sections:                # optional text on the course page, before the syllabus
- title: What you need
  text: Markdown text, lists included.
resources:               # optional links at the end of the course page
- {title: Companion site, url: 'https://example.org/', note: one line}
topics: [basics, practice]
media: [media]           # media folders, relative to the library; also --media or CHATTUTORIAL_MEDIA (path-separated)
statuses: {review: Draft} # optional display names of the statuses
feedback: true           # false: feedback is read-only
login: {header: X-Remote-User, url: /auth/login, logout_url: /auth/logout}   # optional, see below
comments: {api: https://comments.example.org, site: example-tutorials}   # optional ChatComment service
tags:                    # optional tag groups and their vocabularies
  kind:
    label: Kind
    min: 1               # at least this many values per lesson
    max: 1               # at most
    values: {howto: How-to, concept: {label: Concept, note: shown on hover}}
  level:
    label: Level
    primary: true        # the first value is the main one: grouping by this group uses it alone
    values: {basic: Basic, advanced: Advanced}
```

Media folders are searched with their sub-folders (by file name, the folder itself first), so a media library can be
organised in folders.

## Units: topics/&lt;id&gt;.md

```markdown
---
title: Basics
summary: A sentence or two under the unit's title in the syllabus.
lessons: [welcome, layout]
---
Optional, a longer introduction.
```

A lesson may appear in several units. Course order: units in `topics` order, lessons in their unit's order, each lesson
once.

Lessons with a video are numbered, so the third lesson of unit 2 is 2.3. Lessons without one get no number and are
named in a "Coming later" line at the end of the unit. A unit without any video is not shown.

## Lessons: lessons/&lt;id&gt;.md

```markdown
---
title: Welcome
video: welcome.mp4           # looked up in the media folders
duration: '1:30'             # seconds or m:ss; check compares it with the file
status: review               # accepted / review / making / planned
date: '2026-01-01'
summary: One sentence.
cover: welcome-cover.jpg     # optional; default: the .jpg/.jpeg/.png/.webp next to the video
tags: {kind: concept, level: [basic]}
needs: [layout]              # optional, lessons to watch first
level: advanced              # optional, marks the lesson as advanced; default: core, the main line
chapters:
- {at: '0:00', title: Opening}
- {at: '0:45', title: Summary}
links:
- {title: A related page, url: 'https://example.org/'}
lab:                         # optional, pages where the reader can try it
- {title: Online lab, url: 'https://example.org/lab', note: try another number}
---
The text, in Markdown.
```

- The transcript is the `.srt` next to the video (same name): the first line of a cue is the text, further lines a
  second line (a translation, say).
- Lessons in `needs` must exist and come earlier. A lesson of the main line may need only lessons of the main line, so
  the course still works without the advanced lessons. `check` tests this.
- Besides the usual Markdown, the text may use Pandoc's superscripts `x^2^` and subscripts `a~i~` (no spaces inside).
- A lesson with `lab` shows "Try it"; one without shows its `links` as "Related pages".
- `## ` sections of the text titled "Sources", "References" or "Further reading" go after the exercises and the lab; the
  other sections stay under the video.
- A lesson without a `video`, or whose file is missing, is only named at the end of its unit. Lessons with status `accepted` or `review` must have their video, or `check` reports an error.
- `tags` gives one value or a list per group, using vocabulary ids only; `check` reports unknown values and groups
  and counts outside min..max.
- Other front-matter keys are kept as they are, so an import script can store its own fields.

## Exercises: exercises/&lt;id&gt;.md

The file name is the lesson's id. Each `## ` heading starts an exercise, and `### Answer` starts its answer, which the
page shows on a click.

```markdown
## Exercise 1

The question, in Markdown.

### Answer

The steps.
```

`check` reports exercises without a question or an answer, and files for unknown lessons.

## Progress

A lesson is ticked once 90% of it has been watched or "Mark as done" is pressed. The ticks and the last lesson opened
stay in the visitor's browser (`localStorage`) and are not sent to the server.

## Login

The site is read-only by default: watching, and reading existing comments, need no login. The review material appears
only after a login: the Review page (status counts, filters, open feedback), and on lesson pages the status, date, tags,
verdict and sentence feedback. Without a login the server does not send this data either. Commenting, replying, marking
and deleting need a login through the icon at the top right. `login` chooses how:

- absent: the library's own accounts, made with `chattutorial user add <name>` (email addresses accepted) (in the data folder's `users.json`,
  PBKDF2 hashes only). A login sets an HttpOnly, SameSite=Strict session cookie; sessions live in the server's memory
  and end on logout or restart.
- `{header: X-Remote-User, url: …, logout_url: …}`: behind a login gateway that puts the user name in that header; the
  icon links to `url`. Only for a server reachable through the gateway alone, as the header is trusted as it is.
- `false`: no login, everyone may edit (a single-person machine).

Comments and replies record the logged-in name (`who`).

## Verdicts and comments

- Review verdict: the latest per lesson, “pass” or “needs changes” with an optional line, who, when and the video
  version then; in `<data>/verdicts.json`, shown on the Review page's cards and the lesson page. A lesson's status is still
  changed by hand.
- Comments: without a `comments` service (ChatComment) the engine keeps its own, one `<data>/comments/<lesson id>.json`
  per lesson. With ChatComment configured, that is used.
- Both need a login to write, like sentence feedback.

## Feedback data

Press M during playback or click + beside a subtitle. After signing in, open the introduction from the top of Review, the course contents or the home page, even before the first note. Notes and replies can contain text, images or both. Pick files or paste screenshots into the text box. The browser resizes or compresses PNG, JPEG and WebP images to at most 1 MiB each, up to four per entry. Click thumbnails to enlarge. Edit a note to add or remove images. The separate public discussion shows “Editor” for email accounts.

With default login settings, notes and their images require a session. The `images` field lists generated filenames in `.chattutorial/feedback/<lesson id>/`. Deleting a note removes its files. The introduction uses `_guide` and does not count as a lesson. Preserve the whole data folder across deployments. Large submissions use 60 KiB parts. Route all parts and the final request to the same process and allow PUT, POST and PATCH.

One `.chattutorial/feedback/<lesson id>.json` per lesson: comments with `id`, `at`, `cue`, `quote` (the subtitle line
when the comment was written), `body`, `status` (`open` / `done`), `created`, `media` (the video's modification time
then), `who` and `replies`. After a re-cut a comment finds its line by `quote` (the occurrence nearest the old time);
when the line was rewritten it stays at its old time and shows the original line. `chattutorial feedback import`
reads files with the same fields (`filmTime` is read as `media`; a `quote` may span several subtitle lines).

## Checks

`chattutorial check` reports missing titles, unknown statuses, units listing unknown lessons, lessons in no unit
(warning), problems in `needs` and exercises, a missing guide film (warning), missing videos, a `duration` more than 0.5 s off the file, unreadable subtitles or subtitles longer than
the video, and chapters out of order or past the end. It exits with 1 on errors; `--strict` counts warnings too.
