# 做视频的 skill

从一个选题到教程网站上的一课，整条路写在这里：讲课式的文稿、为片子自制的画面、配音和听写核对、出片和检查、审片意见、在网站上发布。内容来自已经交付的一批讲解片（一个系列的两期长片、二十多支算法讲解片、一支仓库导读片）和每一轮的审片意见。给 Claude Code 之类的代理读，也给人读。

English: skills for making explainer films and publishing them as lessons with ChatTutorial — the script, the pictures, the voice and its checks, rendering, review comments and publishing. Each skill is a `SKILL.md`; the scripts are in [`scripts/`](scripts/README.md).

## 先读哪个

| 步骤 | skill | 做什么 |
|---|---|---|
| 全程 | [`film-workflow`](film-workflow/SKILL.md) | 顺序、每一关查什么、哪几步要等人点头、交付什么 |
| 文稿 | [`lecture-script`](lecture-script/SKILL.md) | 像老师在黑板边讲；先讲题干和设定；小例子；弱模型读稿；逻辑链检查 |
| 画面 | [`film-visuals`](film-visuals/SKILL.md) | 画面为片子自制；元素钉在说到的词上；数字现场算；原文和仓库怎么上画面 |
| 配音 | [`narration-voice`](narration-voice/SKILL.md) | 送合成的文字和字幕分开；读音表；每句几遍；整形；拆句；两个识别器听写核对 |
| 出片 | [`film-render-check`](film-render-check/SKILL.md) | 时间轴、联系表、切换、空档、字幕、两遍响度、成片检查 |
| 审片 | [`film-review`](film-review/SKILL.md) | 逐句意见的读、改、回复、标记；状态和结论归谁 |
| 发布 | [`tutorial-publish`](tutorial-publish/SKILL.md) | 课和课程的文件、片库、检查、上线、上线后从外面查 |

[`lessons-learned.md`](lessons-learned.md) 把经验写成一条条规矩，每条带原因。改流程之前先看它：大多数规矩背后都有一支被退回的片子。

## 两份数据，几个脚本共用

脚本不关心画面用什么引擎做，只认两份文件：

**`sentences.jsonl`**：一句一行，是送去合成的文字。

```json
{"key": "2-1_0", "say": "假设要分解的数是两万九千三百二十一。"}
```

`key` 是“镜头_第几句”，只用文件名里能用的字符。`say` 已经按读音表改写过（数字、多音字），字幕仍用原文。

**`schedule.json`**：镜头列表，时间是 1 倍速下镜头内的秒数，由实际配音的时长算出。

```json
[{"id": "2-1", "dur": 9.4, "segments": [
  {"start": 0.35, "end": 4.1, "key": "2-1_0", "wav": "clips/2-1_0.wav",
   "captions": [{"start": 0.35, "end": 2.0, "zh": "假设要分解的数", "en": "Say the number"},
                {"start": 2.0, "end": 4.1, "zh": "是 29321", "en": "is 29321"}]}]}]
```

成片里的时刻 = 封面秒数 + t ÷ 倍速（默认 1.1 倍速、0.2 秒封面）。字幕文件、联系表、成片检查和识别核对都按这一条换算。

## 本机的值不进仓库

ffmpeg 的位置、语音合成的命令、识别模型所在的机器、网站服务器，这些都因机器而异。脚本从环境变量读，或者从仓库外的一个文件读（默认 `~/.config/chattutorial/film.env`，`FILM_ENV` 可以指到别处）。模板是 [`scripts/film.env.example`](scripts/film.env.example)。这个仓库是公开的：主机名、地址、账号、密钥路径、音色 ID、片子和录音都不进来。
