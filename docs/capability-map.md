# 功能范围

| 能力 | 入口 |
|---|---|
| 教程库格式：专题、课、总配置、本机覆盖 | [教程库格式](library-format.md)，`chattutorial.library` |
| 检查：格式、视频、时长、字幕、时间点 | `chattutorial check`，`chattutorial.check` |
| 网站：首页、片单、课程页（播放、时间点、逐句跳转） | `chattutorial serve`，`chattutorial.server` |
| 逐句意见：提、回复、已处理、按原句找回位置、导入 | 课程页，`chattutorial feedback …`，`chattutorial.feedback` |
| 标签组和词表，卡片页筛选与分组 | `tutorial.yml` 的 `tags`，首页 |
| 留言：每课一个 ChatComment 讨论串 | `tutorial.yml` 的 `comments` |
| 示例库 | `chattutorial init`，`chattutorial.scaffold` |

不做：登录和权限（部署时由反向代理或登录网关负责）、视频转码、图文课的单独页面（格式里已留位置）。
