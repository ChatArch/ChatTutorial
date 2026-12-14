# 更新日志

## 未发布

- 教程库格式：`tutorial.yml`、`topics/*.md`、`lessons/*.md`（YAML front matter），可选的 `tutorial.local.yml` 和 `CHATTUTORIAL_MEDIA` 指定本机媒体目录。
- 新命令：`init`（示例库）、`check`（格式、视频文件、时长、字幕、时间点）、`serve`（网站，端口 10387）、`feedback list / reply / done / import`。
- 网站：首页、片单、课程页；播放器按 Range 提供视频，时间点和逐句跳转，逐句意见（回复、已处理、按原句找回位置），可选 ChatComment 留言（固定 v0.4.0 前端，MIT）。
- 新依赖 PyYAML，用来读 front matter 和配置。

## 0.0.1 · 2026-12-15

- 提供 Python 包、命令行帮助、版本查询和命令树。
