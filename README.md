# ChatTutorial

按主题整理自编的图文和视频教程。一课一个文件夹，用 Markdown 写讲义、插图、章节时间点和练习。标题和视频链接直接从讲义中读取。

[教程目录](https://github.com/ChatArch/ChatTutorial/tree/main/tutorials) · [使用文档](https://arch.gh.wzhecnu.cn/ChatTutorial/) · [PyPI](https://pypi.org/project/ChatTutorial/) · [英文版](https://github.com/ChatArch/ChatTutorial/blob/main/README.en.md)

ChatTutorial 有两种用法，可以只用其中一种。

| 想做什么 | 命令 | 教程放在哪里 |
| --- | --- | --- |
| 一课一个文件夹的图文教程 | `new`、`list` | `tutorials/<主题>/<课>/README.md` |
| 一个可以看片、逐句提意见的网站 | `init`、`check`、`serve`、`feedback`、`user` | 有 `tutorial.yml` 的教程库 |

## 写两节摄影课

需要 Python 3.10 或更新版本。在准备保存教程的目录中运行以下命令。

![用 ChatTutorial 新建两节摄影课，再按主题列出标题和讲义路径](docs/assets/examples/photo-lessons.gif)

```bash
python -m pip install ChatTutorial
chattutorial new photo 01-light --title '用窗边光拍静物'
chattutorial new photo 02-angle --title '换个角度拍杯子'
chattutorial list --topic photo
```

打开 `tutorials/photo/01-light/README.md`，直接修改标题和正文。再次运行 `chattutorial list` 就能读到新标题。已有教程不会被覆盖。

## 整理视频

新建时加上 `--video` 就会生成观看链接和章节模板。下面使用示例地址，写作时请换成自己的公开视频链接。

```bash
chattutorial new photo 03-color --title "给画面配色" --video https://example.org/watch/color
chattutorial list --json
```

| 内容 | 存放位置 |
| --- | --- |
| 讲义和时间点 | 每课的 `README.md` |
| 公开插图 | 在讲义旁创建 `images/`，用相对路径引用 |
| 原片和工程 | 每课自带的 `media/`，Git 默认忽略其中的文件 |

工具只在本地创建和读取文件，不上传或备份视频。公开前请检查待提交的文件和链接。想把草稿单独保存，可以给两个命令都加上 `--root drafts`。

## 建一个教程网站

```bash
chattutorial init my-tutorials          # 一个示例教程库
chattutorial check -L my-tutorials      # 格式、视频文件、时长、时间点
chattutorial serve -L my-tutorials      # http://127.0.0.1:10387/
```

教程库是一个文件夹：`tutorial.yml` 写站名、专题顺序、标签和媒体目录，`topics/*.md` 是专题，`lessons/*.md` 是课。视频和同名的 `.srt` 字幕放在媒体目录里，不进 Git。它和上面的 `tutorials/` 目录是两种格式，互不读取。

- **几门课**：`site.yml` 列出几门课时，首页是课程目录，每门课有自己的目录和页面。课可以是一组带影片的课，也可以是一本分章的书（`kind: book`），可分语言。
- **课程**：课程页先介绍课程，再按单元列出大纲。课有编号、时长、“进阶”标记和先修课，学过的会打勾。
- **看片**：课页有播放器、时间点和可点击的逐句文字，下面是讲义、练习和下一课。
- **导引片**：登录后，从校对页顶部或课程目录直接打开导引片校对。
- **意见**：登录后在播放时按 M 或点字幕旁的 ＋，输入意见、选图或粘贴截图。可以编辑、回复、标为已处理。视频重新剪过以后，按原句找回位置。
- **看片结论和留言**：每课可以记“通过”或“要改”，也可以留言。留言可改用 ChatComment 服务。
- **登录**：默认只读，登录后才能编辑。账号用 `chattutorial user add` 建，也可以接登录网关。

[教程库格式](https://arch.gh.wzhecnu.cn/ChatTutorial/library-format/)写明了全部字段。

## 做讲解片的 skill

[`skills/`](skills/README.md) 写了做一支讲解片、再把它放成网站上一课的整条路，给代理读，也给人读：讲课式的文稿和弱模型读稿、为片子自制的画面、配音和两个识别模型的听写核对、出片和联系表、字幕和响度、审片意见、发布一课和一门课。[`skills/lessons-learned.md`](skills/lessons-learned.md) 是一条条带原因的规矩，[`skills/scripts/`](skills/scripts/README.md) 是配套的脚本，机器相关的值从仓库外的配置读。

[命令行参考](https://arch.gh.wzhecnu.cn/ChatTutorial/cli-tree/) · [视频与原片](https://arch.gh.wzhecnu.cn/ChatTutorial/capability-map/#video) · [Python 接口](https://arch.gh.wzhecnu.cn/ChatTutorial/interface-tree/)
