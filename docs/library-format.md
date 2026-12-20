# 教程库格式

一个教程库是一个文件夹：

```text
tutorial.yml          课名、课程首页的文字、语言、单元顺序、媒体目录、留言服务、状态名
tutorial.local.yml    可选，本机覆盖（不进 git），按顶层键覆盖 tutorial.yml
topics/<id>.md        一个单元
lessons/<id>.md       一课
exercises/<id>.md     可选，这一课的练习
.chattutorial/        意见数据（不进 git），可用 data: 指到别处
```

id 就是文件名去掉 `.md`，只用字母、数字、`-` 和 `_`。

## tutorial.yml

```yaml
title: 示例教程
subtitle: 一行副标题
intro: |
  课程首页课名下面的一两句话，Markdown。
lang: zh                 # zh 或 en，界面文字的语言
start: welcome           # “开始第 1 课”按钮打开的课；默认是第一支有视频的课
guide: {file: guide.mp4, title: 先看这支}   # 可选，导引片和它的标题；也可以只写文件名。在媒体目录里找，文件在才显示，封面是它旁边同名的图片
sections:                # 可选，课程首页大纲之前的几段文字
- title: 需要什么基础
  text: Markdown 文字，可以有列表。
resources:               # 可选，课程首页最后的链接
- {title: 配套网站, url: 'https://example.org/', note: 一句说明}
topics: [basics, practice]
media: [media]           # 媒体目录，相对库目录；也可以用 --media 或 CHATTUTORIAL_MEDIA（多个用路径分隔符）
statuses: {review: 待审}  # 可选，改状态的显示名
feedback: true           # false：意见只读
login: {header: X-Remote-User, url: /auth/login, logout_url: /auth/logout}   # 可选，见下
comments: {api: https://comments.example.org, site: example-tutorials}   # 可选，ChatComment 服务
tags:                    # 可选，自定义标签组和词表
  kind:
    label: 类型
    min: 1               # 每课至少几个值
    max: 1               # 至多几个
    values: {howto: 操作, concept: {label: 概念, note: 鼠标悬停时显示的说明}}
  level:
    label: 难度
    primary: true        # 第一个值是主值：按这一组分组时只用它
    values: {basic: 入门, advanced: 进阶}
```

媒体目录连同子文件夹一起找（按文件名，先找目录本身），所以片库可以按专题分文件夹。

## 单元 topics/&lt;id&gt;.md

```markdown
---
title: 入门
title_en: Basics
summary: 一两句话，写在大纲里单元标题下面。
lessons: [welcome, layout]
---
可选，更长的介绍。
```

一课可以出现在几个单元里。课程的顺序是：单元按 `topics` 的顺序，课按单元里的顺序，每课只算一次。

有视频的课自动编号，例如第 2 单元第 3 课是 2.3。没有视频的课不编号，在单元末尾的“以后会补”里列出课名。没有任何视频的单元不显示。

## 课 lessons/&lt;id&gt;.md

```markdown
---
title: 欢迎
title_en: Welcome
video: welcome.mp4           # 在媒体目录里找
duration: '1:30'             # 秒数或 m:ss；check 会和视频文件比对
status: review               # accepted / review / making / planned
date: '2026-01-01'
summary: 一句话简介。
cover: welcome-cover.jpg     # 可选；默认是视频旁边同名的 .jpg/.jpeg/.png/.webp
tags: {kind: concept, level: [basic]}
needs: [layout]              # 可选，先看哪几课
level: advanced              # 可选，标“进阶”；不写就是主线（core）
chapters:
- {at: '0:00', title: 开头}
- {at: '0:45', title: 小结}
links:
- {title: 参考页面, url: 'https://example.org/'}
lab:                         # 可选，“动手”：能自己操作的页面
- {title: 在线实验, url: 'https://example.org/lab', note: 换一个数再试}
---
正文（Markdown）。
```

- 逐句文字取自和视频同名的 `.srt`：每条字幕的第一行是正文，其余行是副行（比如英文）。
- `needs` 里的课要存在，并且排在这一课前面。主线的课只能依赖主线的课，这样跳过“进阶”也能顺着看完。`check` 会查这几条。
- 正文除了常用的 Markdown，还可以写上标 `x^2^` 和下标 `a~i~`（Pandoc 的写法，中间不能有空格）。
- 写了 `lab` 的课显示“动手”，没写的显示 `links`（“相关页面”）。
- 正文里标题是“出处”“参考”“参考文献”或“参考资料”的 `## ` 小节放到练习和动手后面，其余小节在视频下面。
- 没有 `video`，或视频文件找不到的课，只在单元末尾列出课名。状态为 `accepted`、`review` 的课必须有视频，否则 `check` 报错。
- 四种状态的默认显示名：已验收、待看、制作中、未开工。
- `tags` 里每一组写一个值或一个列表，只能用词表里的 id；`check` 报告词表外的值、未知的组、个数不在 min 到 max 之间。
- front matter 里别的键会原样保留，可以给导入脚本记自己的东西。

## 练习 exercises/&lt;id&gt;.md

文件名和课的 id 相同。每个 `## ` 标题是一道题，`### 答案`（或 `### Answer`）后面是答案，网页上点开才显示。

```markdown
## 第 1 题

题目，Markdown。

### 答案

写出步骤。
```

`check` 会报告没有题目、没有答案、或课不存在的练习。

## 学习进度

看到 90% 或点“学完了”，这一课就打勾。进度和上次看到哪一课只存在访客自己的浏览器里（`localStorage`），不发给服务器。

## 登录

网站默认只读：看片、看已有的留言不用登录。登录后才出现校对用的内容：“校对”页（状态数字、筛选、没处理的意见），课页上的状态、日期、标签、看片结论、逐句意见。没登录时，服务器也不发送这些数据。提意见、回复、标记、删除、留言要先点右上角的登录图标。`login` 决定怎样登录：

- 不写：教程库自己的账号，用 `chattutorial user add <名字>` 建，名字可用邮箱（存在数据目录的 `users.json`，只存 PBKDF2 散列）。登录后发一个 HttpOnly、SameSite=Strict 的会话 Cookie，会话在服务器内存里，退出或重启后失效。
- `{header: X-Remote-User, url: …, logout_url: …}`：放在登录网关后面，网关验证身份后把用户名放进这个请求头；登录图标链到 `url`。只用于只能经网关访问的服务，因为请求头按原样采信。
- `false`：不要登录，谁都能编辑（只有自己用的机器）。

意见和回复记下登录的名字（`who`）。

## 看片结论和留言

- 看片结论：每课最新的一条，“通过”或“要改”，可带一句话，记下是谁、什么时候、当时的视频版本；存在 `<数据目录>/verdicts.json`，显示在校对页的卡片和课页上。课文件里的状态仍由人改。
- 留言：没有配置 `comments`（ChatComment）时，用引擎自带的本地留言，每课一个 `<数据目录>/comments/<课 id>.json`。配置了 ChatComment 就用它。
- 两者和逐句意见一样，要登录才能写。

## 意见数据

在课页按 M，或点字幕旁边的 ＋。登录后可从校对页顶部、课程目录或首页播放器下方打开导引片校对，尚无意见时也能打开。意见和回复可只传图片、只写文字或两者一起。选择文件或在输入框粘贴截图，每条最多 4 张，支持 PNG、JPEG、WebP。浏览器自动缩放或压缩，每张上传后不超过 1 MiB。保存后点缩略图看大图，编辑意见时可以增删图片。公开留言区和审片意见分开，公开留言的邮箱署名显示为“编辑”。

在默认登录模式下，意见与图片只有登录后可见。每条的 `images` 保存随机生成的文件名。图片存在 `.chattutorial/feedback/<课 id>/`，删除意见时一起删除。导引片使用 `_guide`，不计入课数。备份或更新站点时请保留整个数据目录。较大的提交分片上传，每片 60 KiB。反向代理需允许 PUT、POST、PATCH，分片和最终请求需到达同一服务进程。

每课一个 `.chattutorial/feedback/<课 id>.json`：

```json
{"lesson": "welcome", "comments": [{
  "id": "c1a2b3c4", "at": 4.2, "cue": 1, "quote": "那一句字幕", "body": "意见",
  "status": "open", "created": "2026-01-01T00:00:00Z", "media": "写意见时视频文件的修改时间",
  "who": "user", "replies": [{"who": "author", "body": "改了", "at": "…"}]}]}
```

视频重新剪过以后，意见按 `quote` 找回它的那一句（同一句出现几次时取离原时间最近的）；那一句改写了就放在原来的时间，并显示写意见时的原句。`chattutorial feedback import` 读入同样字段的文件（`filmTime` 视为 `media`，一条 `quote` 可以跨几句字幕）。

## 检查

`chattutorial check` 报告：缺标题、状态不对、单元里写了不存在的课、不在任何单元里的课（警告）；`needs` 和练习的问题；导引片找不到（警告）；视频找不到；`duration` 和视频长度差超过 0.5 秒；字幕读不出或比视频长；时间点乱序或超出视频。有错误时退出码是 1，`--strict` 把警告也当错误。

## 几门课的站点 site.yml

一个站可以放几门课。站点文件夹里写 `site.yml`，每门课是一个有 `tutorial.yml` 的文件夹：

```yaml
title: {zh: 教材, en: Textbooks}     # 文字可以只写一种，也可以分语言写
subtitle: 一行副标题
intro: 课程目录上面的一两句话，Markdown。
lang: zh                 # 页面打开时的语言
langs: [zh, en]          # 语言切换给出的语言；不写就只有 lang
default: films           # 不带课名的旧地址属于哪门课；不写就是第一门
courses:
- {id: films, path: .}   # “.” 是站点文件夹本身，原来的教程库不用搬
- {id: book, path: courses/book}
login: …                 # 可选，整个站的登录方式，写法同上；不写就用站点文件夹里那个教程库的
```

- 首页是课程目录。每门课的页面在 `#/c/<课 id>` 下：`#/c/films/lesson/welcome`、`#/c/book/read/preface`。数据在 `/api/courses/<课 id>/…`，影片在 `/c/<课 id>/media/…`。
- 不带课名的地址（`#/lesson/<id>`、`/api/site`、`/api/lessons/…`、`/media/<id>`、`/guide`）指向 `default` 那门课。
- 没有 `site.yml` 的教程库就是只有一门课的站，首页直接是课程页。
- 账号归站点，存在站点文件夹的 `.chattutorial/`；意见、结论、留言仍存在各门课自己的数据目录里。学习进度按课分开存在浏览器里。
- `check`、`serve`、`user` 的 `-L` 给站点文件夹；`feedback` 的 `-L` 给那门课的文件夹。
- `site.local.yml` 是本机覆盖，不进 git。课的 `title`、`subtitle`、`intro` 也可以分语言写；站点首页是多出来的一个地址，课程页的版式和只有一门课时一样，导航里多一项“全部课程”。首页不展开各课的目录：每门课一张卡片，写类别、一句话、规模和入口；读过的课在卡片上方有“接着上次”；`site.yml` 的 `updates`（每项 `date` 和 `text`）是“最近更新”；课有封面就放在卡片顶上（影片课取导引片的封面，书取 `cover: assets/<文件>`）。`site.yml` 里的 `sections`（每项 `title` 和 `text`，Markdown）排在卡片下面，`resources`（`title`、`url`、`note`）是页尾的链接。卡片上的一句话取 `summary`，没有就取 `intro`；卡片顶上的小字取课的 `label`（例如“专题”“教材”），没有就写课的种类。
- 首页分两部分：图文（书稿课）和视频（影片课）。`site.yml` 的 `sites` 可以把别的网站也列成卡片（`title`、`url` 必填，可写 `label`、`summary`、`size`、`cover`，`form: films` 时归到视频），点了在新标签页打开；`cover` 是站点文件夹 `assets/` 里的图片；`courses` 里的一项也可以写 `cover`，换掉那门课卡片上的封面。
- `site.yml`（只有一门课时是 `tutorial.yml`）里写 `github: https://github.com/<组织>/<仓库>`，顶栏就多一个 GitHub 标志，链接到那里。

## 书稿课

`tutorial.yml` 里写 `kind: book` 的课是一本书：分部分，章有编号，一章一页，左边是目录。

```text
tutorial.yml          kind: book；title、subtitle、intro、summary；lang、langs；links；source；styles；script
book.<语言>.yml        目录：部分和章（只有一种语言时可以叫 book.yml）
chapters/<语言>/<id>.md 或 .html
assets/               这门课自己的样式、脚本和图片，地址 /c/<课 id>/assets/…
```

```yaml
# tutorial.yml
kind: book
title: {zh: 示例书, en: Sample book}
lang: zh
langs: [zh, en]
start: preface                        # “从头读起”打开的章；默认是第一章
links:                                # 课程页末尾的链接
- {title: {zh: 原站, en: Its own site}, url: 'https://example.org/', note: 一句说明}
source: {title: 正文出处, url: 'https://example.org/repo', note: 正文在哪里维护}
styles: [assets/book.css]             # 只在这门课的页面上加载
script: assets/book.js                # 模块；显示一章后调用它导出的 enhance(元素, {lang, course})
```

```yaml
# book.zh.yml
parts:
- id: front
  title: 前言
  intro: 部分标题下面的一句话。
  chapters:
  - {id: preface, title: 前言, number: ''}     # number 写空就不编号
- id: main
  title: 正文
  label: 第一部分
  chapters:
  - {id: first, title: 第一章, number: '1', label: 第 1 章}
  - {id: lab, title: 实验, number: '', url: 'https://example.org/lab'}   # 有 url 的条目链到别处，没有正文文件
```

- 不写 `number` 的章全书连续编号 1、2、3……；自己编号的书（前言不编号、附录 A、B）每章写 `number`，还可以写 `label`（“第 3 章”“附录 A”）。
- `.md` 的章用网站自带的 Markdown。`.html` 的章原样显示，给自带渲染器的书用（公式、表格、图）；它和课文件夹里别的文件一样，要是可信的内容。开头的 `<h1>` 不显示，标题由页面写。
- 章内链接到另一章写 `#/read/<id>`，到某一节加 `?section=<小节标题的 id>`。带 `id` 的 `<h2>` 列为“本章各节”。
- 各语言的目录要列出同样的章。`check` 查每章都有文件、各语言一致、章内链接指向存在的章、`styles` 和 `script` 在 `assets/` 下。
- 书稿课没有影片、逐句意见和校对页。
