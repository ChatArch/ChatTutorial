# Library format

A tutorial library is a folder:

```text
tutorial.yml          site title, intro, language, topic order, media folders, comment service, status names
tutorial.local.yml    optional local overrides (not in git), replacing top-level keys of tutorial.yml
topics/<id>.md        one topic
lessons/<id>.md       one lesson
.chattutorial/        feedback data (not in git); `data:` moves it elsewhere
```

An id is the file name without `.md`: letters, digits, `-` and `_`.

## tutorial.yml

```yaml
title: Example tutorials
subtitle: One line under the title
intro: |
  The home page's introduction, in Markdown.
lang: en                 # zh or en: the interface language
start: welcome           # the lesson behind "Start here"; default: the first lesson with a video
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

## Topics: topics/&lt;id&gt;.md

```markdown
---
title: Basics
lessons: [welcome, layout]
---
The topic's introduction.
```

A lesson may appear in several topics. Reading order: topics in `topics` order, lessons in their topic's order, each
lesson once.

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
chapters:
- {at: '0:00', title: Opening}
- {at: '0:45', title: Summary}
links:
- {title: A related page, url: 'https://example.org/'}
---
The text, in Markdown.
```

- The transcript is the `.srt` next to the video (same name): the first line of a cue is the text, further lines a
  second line (a translation, say).
- A lesson without a `video`, or whose file is missing, is listed in the contents, topics and catalog but has no
  lesson page. Lessons with status `accepted` or `review` must have their video, or `check` reports an error.
- `tags` gives one value or a list per group, using vocabulary ids only; `check` reports unknown values and groups
  and counts outside min..max.
- Other front-matter keys are kept as they are, so an import script can store its own fields.

## Login

The site is read-only by default: watching and reading feedback need no login; commenting, replying, marking and
deleting need a login through the icon at the top right. `login` chooses how:

- absent: the library's own accounts, made with `chattutorial user add <name>` (in the data folder's `users.json`,
  PBKDF2 hashes only). A login sets an HttpOnly, SameSite=Strict session cookie; sessions live in the server's memory
  and end on logout or restart.
- `{header: X-Remote-User, url: …, logout_url: …}`: behind a login gateway that puts the user name in that header; the
  icon links to `url`. Only for a server reachable through the gateway alone, as the header is trusted as it is.
- `false`: no login, everyone may edit (a single-person machine).

Comments and replies record the logged-in name (`who`).

## Verdicts and comments

- Review verdict: the latest per lesson, “pass” or “needs changes” with an optional line, who, when and the video
  version then; in `<data>/verdicts.json`, shown on cards, the catalog and the lesson page. A lesson's status is still
  changed by hand.
- Comments: without a `comments` service (ChatComment) the engine keeps its own, one `<data>/comments/<lesson id>.json`
  per lesson. With ChatComment configured, that is used.
- Both need a login to write, like sentence feedback.

## Feedback data

One `.chattutorial/feedback/<lesson id>.json` per lesson: comments with `id`, `at`, `cue`, `quote` (the subtitle line
when the comment was written), `body`, `status` (`open` / `done`), `created`, `media` (the video's modification time
then), `who` and `replies`. After a re-cut a comment finds its line by `quote` (the occurrence nearest the old time);
when the line was rewritten it stays at its old time and shows the original line. `chattutorial feedback import`
reads files with the same fields (`filmTime` is read as `media`; a `quote` may span several subtitle lines).

## Checks

`chattutorial check` reports missing titles, unknown statuses, topics listing unknown lessons, lessons in no topic
(warning), missing videos, a `duration` more than 0.5 s off the file, unreadable subtitles or subtitles longer than
the video, and chapters out of order or past the end. It exits with 1 on errors; `--strict` counts warnings too.
