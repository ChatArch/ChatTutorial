# ChatTutorial

用 Markdown 管理视频教程，并把它们当作一个网站来看：按专题收纳每一课，播放、按时间点和逐句跳转，在某一句上提意见，接留言服务。

```bash
python -m pip install ChatTutorial
chattutorial init my-tutorials          # 一个示例教程库
chattutorial check -L my-tutorials      # 格式、视频文件、时长、时间点
chattutorial serve -L my-tutorials      # http://127.0.0.1:10387/
```

教程库是一个文件夹：`tutorial.yml`（站名、专题顺序、媒体目录、留言服务），`topics/*.md`（专题），`lessons/*.md`（每课一个 Markdown 文件，开头写标题、视频、时长、状态、时间点、相关链接）。视频和同名的 `.srt` 字幕放在媒体目录里，不进 git。格式见[文档](docs/library-format.md)。

- **网站**：首页（专题 → 课）、片单（全部课一张表）、课程页（播放器、时间点、逐句文字、意见、留言、上一课和下一课）。服务器只用标准库。
- **意见**：挂在某一句字幕上，可以回复、标为已处理；视频重新剪过以后按原句找回位置。`chattutorial feedback list / reply / done / import` 在命令行读写同一份数据。
- **登录**：默认只读，右上角登录后才能提意见和编辑；账号用 `chattutorial user add` 建，也可以接登录网关。
- **标签与卡片**：`tutorial.yml` 定义自己的标签组和词表；首页是卡片页，可按状态和标签筛选、分组，筛选写进地址。
- **留言**：在 `tutorial.yml` 配 `comments: {api, site}` 后，每课一个 ChatComment 讨论串；不配就不显示。

需要 Python 3.10 或更新版本。
