# ChatTutorial

把自编教程按主题放在电脑上。每课都有一个独立的文件夹，用 Markdown 写步骤、插图和练习，也可以附上公开视频链接和章节时间点。

也可以用 `tutorial.yml` 建一个教程网站，在浏览器里看片、逐句提意见。两种用法的文件格式不同，可以只用其中一种。

<div class="grid cards" markdown>

-   **按主题整理课程**

    创建两节摄影课，按主题查找讲义。

    [查看命令实录](#start)

-   **整理视频素材**

    把原片留在本地，给读者一份带时间点的讲义。

    [管理视频和原片](capability-map.md#video)

-   **查找教程**

    按主题筛选，或输出 JSON 供其他工具读取。

    [查看命令和选项](cli-tree.md)

-   **用 Python 整理目录**

    读取每课的标题、视频地址和文件路径。

    [查看 Python 接口](interface-tree.md)

-   **建一个教程网站**

    看片、跳转、逐句提意见，登录后编辑。

    [启动网站](#site)

</div>

## 创建两节摄影课 { #start }

在准备用来存放教程的目录中，用 Python 3.10 或更新版本运行以下命令。

![用 ChatTutorial 新建两节摄影课，再按主题列出标题和讲义路径](assets/examples/photo-lessons.gif)

```bash
python -m pip install ChatTutorial
chattutorial new photo 01-light --title '用窗边光拍静物'
chattutorial new photo 02-angle --title '换个角度拍杯子'
chattutorial list --topic photo
```

打开 `tutorials/photo/01-light/README.md`，把模板里的第一步换成“把杯子放到窗边，让光从侧面照进来”。保留首行的 `# ` 和课名，保存后再运行 `chattutorial list` 就能看到最新标题。

想把教程放在其他目录，可以给创建和查询命令都加上 `--root my-lessons`。运行 `chattutorial --help` 查看帮助。

## 建一个教程网站 { #site }

```bash
chattutorial init my-tutorials
chattutorial check -L my-tutorials
chattutorial serve -L my-tutorials      # http://127.0.0.1:10387/
```

`init` 建一个示例教程库，`check` 检查格式和视频文件，`serve` 启动网站。把视频和同名的 `.srt` 字幕放进媒体目录，再在 `lessons/` 里为每课写一个 Markdown 文件。

网站默认只读。要提意见或编辑，先运行 `chattutorial user add <名字> -L my-tutorials` 建账号，再从网页右上角登录。

接着看[教程库格式](library-format.md)、[网站的功能](capability-map.md#site)和[网站命令](cli-tree.md#site)。
