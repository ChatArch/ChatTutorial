# Command line

`new` and `list` manage Markdown lessons, one folder each. `init`, `check`, `serve`, `feedback` and `user` are for the [tutorial site](#site).

## Create and find lessons

```bash
chattutorial new photo 01-light --title "Window light" --video https://example.org/watch/1
chattutorial list --topic photo --json
```

Replace the example URL with a public video link or omit the option for a written guide. The command prints the path to the guide and refuses to overwrite an existing lesson.

| Command | Arguments | Behavior |
| --- | --- | --- |
| `new` | `TOPIC SLUG` | Topic and lesson folder names, in that order |
| `new` | `--title` | First heading of the guide |
| `new` | `--video` | Optional HTTP or HTTPS link. Encode parentheses as `%28` and `%29` |
| `new` | `-i`, `-I` | Force or disable prompts. Supply all required inputs with `-I` in scripts |
| `list` | `--topic`, `--json` | List all lessons by default, filter by topic or emit a JSON array |
| Both | `--root` | Collection directory, defaults to `tutorials` under the working directory |

## Build the site and handle feedback { #site }

```bash
chattutorial init my-tutorials
chattutorial check -L my-tutorials
chattutorial serve -L my-tutorials
```

These commands work on a library with a `tutorial.yml`. See the [library format](library-format.md). `check`, `serve` and `user` also take a site folder with a `site.yml` (several courses; same page).

| Command | What it does |
|---|---|
| `init [TARGET]` | Create an example library in TARGET (default: here); `--force` overwrites an existing `tutorial.yml` |
| `check` | Check format, video files, durations (`--tolerance`, default 0.5 s), subtitles and chapters; exit 1 on errors, `--strict` counts warnings |
| `serve` | Serve the site, default `127.0.0.1:10387`; read-only until someone logs in; `--read-only` offers no login |
| `user add/list/remove` | Accounts that may log in and edit (in the data folder's `users.json`, hashes only) |
| `feedback list [LESSON]` | Open comments (`--all` includes done ones) with the line each belongs to now |
| `feedback reply LESSON ID TEXT` | Reply; `--done` also marks it done, `--who` names the replier (default author) |
| `feedback done LESSON ID` | Mark done; `--reopen` opens it again |
| `feedback import LESSON FILE` | Merge a feedback JSON file, skipping ids already present |

`-L/--library` is the library folder (default: here); `--media` adds a media folder (repeatable), searched before the configured ones.

## Full command tree

Use `chattutorial --tree` to print the tree below, or `--tree-brief` to hide parameters. Add `--help` to any command for details, for example `chattutorial new --help` or `chattutorial feedback list --help`.

```text
chattutorial
├── --help  # Show this message and exit.
├── --version  # Show the version and exit.
├── --tree  # Print the registered CLI tree and exit.
├── --tree-brief  # Print the registered CLI tree without parameter signatures and exit.
├── check [--library LIBRARY] [--media MEDIA] [--tolerance TOLERANCE] [--strict]  # Check the library's format, media files, durations and chapters.
├── feedback  # Read and answer sentence feedback.
│   ├── done <LESSON> <COMMENT-ID> [--library LIBRARY] [--reopen]  # Mark a comment done (or open again).
│   ├── import <LESSON> <SOURCE> [--library LIBRARY]  # Merge a review JSON file (comments with at, quote, body, status, replies) into LESSON.
│   ├── list [LESSON] [--library LIBRARY] [--media MEDIA] [--all]  # List open comments (of one LESSON, or of every lesson).
│   └── reply <LESSON> <COMMENT-ID> <TEXT> [--library LIBRARY] [--done] [--who WHO]  # Reply to a comment (and optionally mark it done).
├── init [TARGET] [--force]  # Create an example library in TARGET.
├── list [--topic TOPIC] [--json] [--root ROOT]  # List tutorials by topic and slug, including video links.
├── new [TOPIC] [SLUG] [--title TITLE] [--video VIDEO] [--root ROOT] [--interactive]  # Create a lesson with a Markdown outline and a local media folder.
├── serve [--library LIBRARY] [--media MEDIA] [--host HOST] [--port PORT] [--read-only]  # Serve the site for a library.
└── user  # Accounts that may edit on the site (stored in the library's data folder).
    ├── add <NAME> [--library LIBRARY] [--password-stdin]  # Add an account, or set a new password for it.
    ├── list [--library LIBRARY]  # List the accounts.
    └── remove <NAME> [--library LIBRARY]  # Remove an account.
```
