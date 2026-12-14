# ChatTutorial

用 Markdown 管理视频教程，并把它们当作一个网站来看。需要 Python 3.10 或更高版本。

```bash
python -m pip install ChatTutorial
chattutorial init my-tutorials
chattutorial check -L my-tutorials
chattutorial serve -L my-tutorials      # http://127.0.0.1:10387/
```

- [教程库格式](library-format.md)：专题、课、配置、意见数据。
- [命令行](cli-tree.md)、[功能范围](capability-map.md)、[Python 接口](interface-tree.md)。
