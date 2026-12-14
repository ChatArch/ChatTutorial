# 命令行

## 创建和查找教程

```bash
chattutorial new photo 01-light --title "用窗边光拍静物" --video https://example.org/watch/1
chattutorial list --topic photo --json
```

把示例地址换成公开视频链接。只写图文时省略 `--video`。成功后会输出讲义路径，已有文件夹不会被覆盖。

| 命令 | 参数 | 用法 |
| --- | --- | --- |
| `new` | `TOPIC SLUG` | 主题和课名目录，按此顺序传入 |
| `new` | `--title` | 讲义首行的标题 |
| `new` | `--video` | 可选的 HTTP 或 HTTPS 地址，含括号时用 `%28`、`%29` 转义 |
| `new` | `-i`、`-I` | 强制交互或禁用补问。脚本建议使用 `-I` 并提供完整参数 |
| `list` | `--topic`、`--json` | 默认列出全部，可按主题筛选或输出 JSON 数组 |
| 两者 | `--root` | 教程根目录，默认为当前目录下的 `tutorials` |

## 完整命令树

用 `chattutorial --tree` 查看下列命令，`--tree-brief` 会隐藏参数。单条命令的具体用法见 `chattutorial new --help` 和 `chattutorial list --help`。

```text
chattutorial
├── --help  # Show this message and exit.
├── --version  # Show the version and exit.
├── --tree  # Print the registered CLI tree and exit.
├── --tree-brief  # Print the registered CLI tree without parameter signatures and exit.
├── list [--topic TOPIC] [--json] [--root ROOT]  # List tutorials by topic and slug, including video links.
└── new [TOPIC] [SLUG] [--title TITLE] [--video VIDEO] [--root ROOT] [--interactive]  # Create a lesson with a Markdown outline and a local media folder.
```
