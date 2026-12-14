# CLI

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
├── serve [--library LIBRARY] [--media MEDIA] [--host HOST] [--port PORT] [--read-only]  # Serve the site for a library.
└── user  # Accounts that may edit on the site (stored in the library's data folder).
    ├── add <NAME> [--library LIBRARY] [--password-stdin]  # Add an account, or set a new password for it.
    ├── list [--library LIBRARY]  # List the accounts.
    └── remove <NAME> [--library LIBRARY]  # Remove an account.
```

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
