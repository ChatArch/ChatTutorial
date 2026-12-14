# Features

| Capability | Entry point |
|---|---|
| Library format: topics, lessons, config, local overrides | [Library format](library-format.en.md), `chattutorial.library` |
| Checks: format, videos, durations, subtitles, chapters | `chattutorial check`, `chattutorial.check` |
| Site: home, catalog, lesson page (player, chapters, transcript) | `chattutorial serve`, `chattutorial.server` |
| Sentence feedback: comment, reply, done, re-anchoring, import | lesson page, `chattutorial feedback …`, `chattutorial.feedback` |
| Tag groups and vocabularies; card page filters and grouping | `tags` in `tutorial.yml`, home page |
| Comments: one ChatComment thread per lesson | `comments` in `tutorial.yml` |
| Example library | `chattutorial init`, `chattutorial.scaffold` |

Not included: sign-in and permissions (left to a reverse proxy or login gateway when deployed), transcoding, separate
pages for text-only lessons (the format already allows them).
