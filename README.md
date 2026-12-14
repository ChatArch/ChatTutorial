# ChatTutorial

按主题整理自编的图文和视频教程。一课一个文件夹，用 Markdown 写讲义、插图、章节时间点和练习。标题和视频链接直接从讲义中读取。

[教程目录](https://github.com/ChatArch/ChatTutorial/tree/main/tutorials) · [使用文档](https://arch.gh.wzhecnu.cn/ChatTutorial/) · [PyPI](https://pypi.org/project/ChatTutorial/) · [英文版](https://github.com/ChatArch/ChatTutorial/blob/main/README.en.md)

## 写第一课

需要 Python 3.10 或更新版本。在准备保存教程的目录中运行以下命令。

```bash
python -m pip install ChatTutorial
chattutorial new photo 01-light --title "用窗边光拍静物"
chattutorial list --topic photo
```

打开 `tutorials/photo/01-light/README.md`，直接修改标题和正文。再次运行 `chattutorial list` 就能读到新标题。已有教程不会被覆盖。

## 整理视频

新建时加上 `--video` 就会生成观看链接和章节模板。下面使用示例地址，写作时请换成自己的公开视频链接。

```bash
chattutorial new photo 02-angle --title "换个角度拍杯子" --video https://example.org/watch/angle
chattutorial list --json
```

| 内容 | 存放位置 |
| --- | --- |
| 讲义和时间点 | 每课的 `README.md` |
| 公开插图 | 在讲义旁创建 `images/`，用相对路径引用 |
| 原片和工程 | 每课自带的 `media/`，Git 默认忽略其中的文件 |

工具只在本地创建和读取文件，不上传或备份视频。公开前请检查待提交的文件和链接。想把草稿单独保存，可以给两个命令都加上 `--root drafts`。

[命令行参考](https://arch.gh.wzhecnu.cn/ChatTutorial/cli-tree/) · [视频与原片](https://arch.gh.wzhecnu.cn/ChatTutorial/capability-map/#video) · [Python 接口](https://arch.gh.wzhecnu.cn/ChatTutorial/interface-tree/)
