# ChatTutorial

Manage video tutorials as Markdown and read them as a site: lessons grouped by topic, a player with chapters and a
clickable transcript, feedback pinned to single subtitle lines, and an optional comment service.

```bash
python -m pip install ChatTutorial
chattutorial init my-tutorials          # an example library
chattutorial check -L my-tutorials      # format, video files, durations, chapters
chattutorial serve -L my-tutorials      # http://127.0.0.1:10387/
```

A library is a folder: `tutorial.yml` (site title, topic order, media folders, comment service), `topics/*.md` and
`lessons/*.md` (one Markdown file per lesson; its front matter gives the title, video, length, status, chapters and
links). Videos and their `.srt` subtitles (same name) live in a media folder, outside git. See the
[library format](docs/library-format.en.md).

- **Site**: home (topics and lessons), catalog (every lesson in one table), lesson page (player, chapters, transcript,
  feedback, comments, previous / next). The server uses the standard library only.
- **Feedback**: pinned to a subtitle line, with replies and a done state; found again by its line after the video is
  re-cut. `chattutorial feedback list / reply / done / import` work on the same data.
- **Login**: read-only by default; log in at the top right to comment and edit. Accounts come from
  `chattutorial user add`, or from a login gateway.
- **Tags and cards**: `tutorial.yml` defines its own tag groups and vocabularies; the home page is a card page,
  filtered and grouped by status and tags, with the filters in the address.
- **Comments**: set `comments: {api, site}` in `tutorial.yml` for one ChatComment thread per lesson; without it the
  section is not shown.

Requires Python 3.10 or later.
