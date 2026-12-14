# Command line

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

## Full command tree

Use `chattutorial --tree` to print the tree below, or `--tree-brief` to hide parameters. See `chattutorial new --help` and `chattutorial list --help` for details.

```text
chattutorial
├── --help  # Show this message and exit.
├── --version  # Show the version and exit.
├── --tree  # Print the registered CLI tree and exit.
├── --tree-brief  # Print the registered CLI tree without parameter signatures and exit.
├── list [--topic TOPIC] [--json] [--root ROOT]  # List tutorials by topic and slug, including video links.
└── new [TOPIC] [SLUG] [--title TITLE] [--video VIDEO] [--root ROOT] [--interactive]  # Create a lesson with a Markdown outline and a local media folder.
```
