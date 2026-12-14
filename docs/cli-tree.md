# 命令行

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

| 命令 | 作用 |
|---|---|
| `init [TARGET]` | 在 TARGET（默认当前目录）建一个示例库；已有 `tutorial.yml` 时要 `--force` |
| `check` | 检查格式、视频文件、时长（`--tolerance`，默认 0.5 秒）、字幕和时间点；有错误时退出码 1，`--strict` 把警告也算上 |
| `serve` | 启动网站，默认 `127.0.0.1:10387`；网站默认只读，登录后才能编辑；`--read-only` 不提供登录 |
| `user add/list/remove` | 管理能在网站上登录编辑的账号（存在数据目录的 `users.json`，只存口令散列） |
| `feedback list [LESSON]` | 列出未处理的意见（`--all` 含已处理），带当前对应的那一句 |
| `feedback reply LESSON ID TEXT` | 回复一条意见，`--done` 同时标为已处理，`--who` 回复人（默认 author） |
| `feedback done LESSON ID` | 标为已处理，`--reopen` 重新打开 |
| `feedback import LESSON FILE` | 读入意见 JSON，按 id 去重 |

`-L/--library` 指教程库目录（默认当前目录）；`--media` 加一个媒体目录，可以写多次，排在配置的目录前面。
