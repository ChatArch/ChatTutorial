# ChatTutorial

把自编教程按主题放在电脑上。每课都有一个独立的文件夹，用 Markdown 写步骤、插图和练习，也可以附上公开视频链接和章节时间点。

<div class="grid cards" markdown>

-   **写第一课**

    从一篇图文教程开始。有视频时再加链接。

    [创建一课](#start)

-   **整理视频素材**

    把原片留在本地，给读者一份带时间点的讲义。

    [管理视频和原片](capability-map.md#video)

-   **查找教程**

    按主题筛选，或输出 JSON 供其他工具读取。

    [查看命令和选项](cli-tree.md)

-   **用 Python 整理目录**

    读取每课的标题、视频地址和文件路径。

    [查看 Python 接口](interface-tree.md)

</div>

## 创建一课 { #start }

在准备用来存放教程的目录中，用 Python 3.10 或更新版本运行以下命令。

```bash
python -m pip install ChatTutorial
chattutorial new photo 01-light --title "用窗边光拍静物"
chattutorial list --topic photo
```

打开 `tutorials/photo/01-light/README.md`，把模板里的第一步换成“把杯子放到窗边，让光从侧面照进来”。保留首行的 `# ` 和课名，保存后再运行 `chattutorial list` 就能看到最新标题。

想把教程放在其他目录，可以给创建和查询命令都加上 `--root my-lessons`。运行 `chattutorial --help` 查看帮助。
