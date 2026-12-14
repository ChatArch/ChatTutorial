# ChatTutorial

Organize original written and video tutorials by topic. Each lesson has a Markdown guide with steps, illustrations, optional video timestamps and exercises. The CLI reads titles and video links from the guides.

[Chinese](README.md) · [Documentation](https://arch.gh.wzhecnu.cn/ChatTutorial/en/) · [PyPI](https://pypi.org/project/ChatTutorial/)

## Write a lesson

Use Python 3.10 or newer. Run these commands in the directory where you want to store your collection.

```bash
python -m pip install ChatTutorial
chattutorial new photo 01-light --title "Window light"
chattutorial list --topic photo
```

Edit `tutorials/photo/01-light/README.md`. The Chinese template can be rewritten in any language. Keep the title on the first line after `# `. The next listing picks up edits automatically. Existing lessons are never overwritten.

## Add a video

Replace the example URL with a public video link. The new guide includes a link and space for chapter timestamps.

```bash
chattutorial new photo 02-angle --title "Try another angle" --video https://example.org/watch/angle
chattutorial list --json
```

Put shareable illustrations in an `images/` folder next to the guide. Keep raw footage and editing projects in the lesson’s `media/` directory, which includes a Git ignore rule. ChatTutorial keeps files local and does not upload or back up videos. Check staged files and links before sharing. Pass `--root drafts` to both commands to keep a separate draft collection.

[CLI guide](https://arch.gh.wzhecnu.cn/ChatTutorial/en/cli-tree/) · [Media guide](https://arch.gh.wzhecnu.cn/ChatTutorial/en/capability-map/#video) · [Python API](https://arch.gh.wzhecnu.cn/ChatTutorial/en/interface-tree/)
