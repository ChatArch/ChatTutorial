# 更新日志

## 未发布

- 站点首页分图文和视频两部分；`site.yml` 的 `sites` 把别的网站也列成卡片，封面取站点 `assets/` 里的图片（`/site-assets/<文件>`）。

- 一个站可以放几门课：站点文件夹里的 `site.yml` 列出各门课，首页是课程目录，每门课的页面在 `#/c/<课 id>` 下，数据在 `/api/courses/<课 id>/…`。不带课名的旧地址指向默认课。没有 `site.yml` 的教程库照旧是只有一门课的站。
- 新的课程种类“书稿”（`kind: book`）：`book.<语言>.yml` 写部分和章，章是 `chapters/<语言>/<id>.md` 或 `.html`，可带自己的样式和脚本（`assets/`）。左侧目录、编号章节、本章各节、上一章和下一章。
- 站点首页：站点简介和规模、“接着上次”、每门课一张卡片（封面、定位、适合谁、规模、入口）、最近更新；`site.yml` 的 `updates`、`sections`、`resources` 和课的 `label`、`audience` 提供这些内容。课程页的版式不变，导航多一项“全部课程”。
- 顶栏的 GitHub 标志：配置里写 `github: <仓库地址>` 就显示。
- 语言切换：站点声明两种语言时，顶栏可切换界面文字，书稿课按语言取章节。
- 账号归站点。`check` 逐课检查，`user` 的 `-L` 可以给站点文件夹。

- 登录后，校对页顶部和课程目录常驻导引片入口，不计入课数。

- 登录账号支持邮箱。公开留言隐藏邮箱署名。
- 课页和导引片可逐句校对。意见和回复可选图或粘贴截图，仅审片者可见。`feedback list` 列出图片位置。

新增教程网站：用 `tutorial.yml` 建一个可以看片、逐句提意见的网站。代码在子包 `chattutorial.site`；0.0.2 的 `new`、`list` 和 `chattutorial.library` 不变。

- 教程库格式：`tutorial.yml`、`topics/*.md`、`lessons/*.md`（YAML front matter），可选的 `tutorial.local.yml` 和 `CHATTUTORIAL_MEDIA` 指定本机媒体目录。
- 新命令：`init`（示例库）、`check`（格式、视频文件、时长、字幕、时间点）、`serve`（网站，端口 10387）、`feedback list / reply / done / import`。
- 网站按一门课组织：课程首页（`intro`、`guide` 导引片、`sections`、按单元的大纲、`resources`），课自动编号，`level: advanced` 标“进阶”，`needs` 写先修课，`exercises/<id>.md` 写练习，`lab` 写动手的页面，按标签找课的索引页。学习进度只存在访客的浏览器里。`check` 检查先修课的顺序、主线不依赖进阶、练习有题有答案。
- 播放器按 Range 提供视频，时间点和逐句跳转，逐句意见（回复、已处理、按原句找回位置），可选 ChatComment 留言（固定 v0.4.0 前端，MIT）。
- 新依赖 PyYAML，用来读 front matter 和配置。
- 标签：`tutorial.yml` 定义标签组和词表（个数上下限、主值），课文件写 `tags`，`check` 校验。
- 媒体目录连子文件夹一起找；封面图（`cover`，或视频旁同名图片），`/media/<id>/cover`。
- 经 HTTPS 访问（反向代理给出 `X-Forwarded-Proto: https`）时登录 Cookie 带 Secure；未预料的错误只回“server error”，细节写日志。
- 网站默认只读，右上角登录后才能提意见和编辑：教程库自己的账号（`chattutorial user add/list/remove`，PBKDF2 散列、HttpOnly 会话 Cookie），或登录网关传来的用户名（`login.header`），或 `login: false` 不要登录。
- 课页：单元、编号和课名、简介、先修课，播放器和逐句文字，正文、练习、动手、出处，“学完了”和下一课，留言。
- 桌面上逐句栏和播放器一样高，栏内滚动；触屏上不显示键盘提示。正文支持上标 `x^2^` 和下标 `a~i~`。
- 校对用的内容（状态、日期、逐句意见、看片结论）登录后才显示，没登录时服务器也不发送。
- 看片结论（通过 / 要改，一句话，谁、何时）和本地留言（没有配置 ChatComment 时），都要登录才能写。
- 校对页（登录后）：统计行、没处理的意见、按状态和各标签组多选筛选、按专题/标签组/日期分组，筛选写进地址；卡片有封面、时长、状态、标签、意见数、留言数和结论。从校对页打开的课，上一课、下一课沿校对页的顺序走。

## 0.0.2 · 2026-12-15

- 用 `chattutorial new` 按主题建立图文教程，可选填视频地址，生成带章节时间点的讲义。
- 新课的 `media/` 默认忽略原片和剪辑工程。已有教程不会被覆盖。
- 用 `chattutorial list` 按主题查阅讲义，可用 `--json` 导出清单。
- 提供创建教程、查询清单的 Python 接口和中英文用法示例。

## 0.0.1 · 2026-12-15

- 提供 Python 包、命令行帮助、版本查询和命令树。
