---
name: film-render-check
description: 由真实配音时长排时间轴、录关键帧拼联系表、出片（1.1 倍速、封面、混音、两遍 loudnorm 到 −16 LUFS）、生成字幕，以及成片的检查：格式和 faststart、响度和真峰值、切换、静音段、总长、字幕、逐格看联系表。出片或改片之后、给人看之前使用。
---

# 出片和检查

## 一、时间轴跟着配音

- 先配音，再定时间轴。由每句整形后的时长生成 `schedule.json`（格式见 [`../README.md`](../README.md)）：
  镜头时长 = max(设计时长, 句首留白 0.35 秒 + 各句时长 + 句间间隔 + 句末留白 0.4 秒)。
- 句间间隔约 0.45 秒，新段落约 0.9 秒；最后一句之后画面最多再留 1.3 秒左右（某个镜头要多看一会儿的单独设）。
- 镜头放不下时先变速，最多 1.06 倍；还不够就延长镜头，不压到听不清。
- 用估计时长排的时间轴（还没配音）只能用来做画面，出片脚本要拒绝它。

## 二、关键帧联系表

出片前，在真实时间轴上把改过的镜头各录几帧（例如 35%、72%、97% 处，或者说到某个词的时刻），拼成一张图逐格看；出片后从成片里抽一套再看：

```bash
python3 scripts/frame_sheet.py output/<片名>.mp4 playground/sheets/final.png --count 24
python3 scripts/frame_sheet.py output/<片名>.mp4 playground/sheets/shots.png --schedule schedule.json --fracs 0.35,0.72,0.97 --cover 0.2
```

每格查：文字和图形相撞；字幕重叠、越界、缺字；画面和那一句话对不对得上（高亮落在正在说的那句上、数字在说到时出现）；片尾卡排版（最后一个字单独换行这类小毛病也记下）。`OUT.txt` 记着每格的时刻和镜头，方便找回去。

## 三、出片

- 每个镜头录成无声 MP4（30 fps，H.264 CRF 18），拼接；旁白按时间表铺好，配乐（如果有）在解说期间再压低约 6–7 dB，整体在旁白下 20 dB 左右；限幅以后整段归一化。
- 整片（画面和声音）1.1 倍速播放，音高不变（atempo），开头放 0.2 秒封面。字幕和所有按时刻的检查都按“封面 + t ÷ 1.1”换算。
- 响度两遍 loudnorm：横屏长片 −16 LUFS，竖屏短片 −14 LUFS，只有配乐的无配音版约 −23 LUFS；真峰值目标 −2.0 dBTP，这样 AAC 编码后仍在 −1.5 dBTP 以内。单遍会偏 0.2–1 LU。

```bash
python3 scripts/loudnorm.py raw.mov output/<片名>.mp4 --target -16      # 两遍，画面直接拷贝，加 faststart
python3 scripts/loudnorm.py --measure output/<片名>.mp4
```

## 四、字幕

- 字幕文字直接取自分镜，时间取自 `schedule.json`，不用语音识别生成。
- 横屏每行不超过 18 个字，竖屏不超过 12 个字；每条最好显示 1 秒以上；中文一行、英文一行。
- 烧录进画面的同时导出 SRT（网站的逐句文字和逐句意见都靠它）。

```bash
python3 scripts/captions.py srt schedule.json output/<片名>.srt --speed 1.1 --cover 0.2
python3 scripts/captions.py check output/<片名>.srt --film output/<片名>.mp4
```

## 五、成片检查（关卡 E）

```bash
python3 scripts/check_film.py output/<片名>.mp4 --schedule schedule.json --speed 1.1 --cover 0.2 [--fixed-layout]
python3 scripts/check_pauses.py sentences.jsonl CLIPS --schedule schedule.json
```

- **格式**：时长、分辨率、帧率、编码；索引在文件开头（faststart），网页才能边下边播。
- **响度**：−16 LUFS ± 0.5，真峰值 ≤ −1 dBTP；最安静的几个时刻，找出死寂的一段。
- **总长**：等于封面 + 时间表合计 ÷ 倍速。
- **切换**：每处切换前后各取一帧比较（不含字幕条）。固定版面的片子要求 0 像素差，有差就是跳变；自由构图的片子看差值是否在预期的镜头上。
- **空档**：句间超过 2.5 秒没有解说的地方画面必须在动，不动就把那个镜头的尾巴缩到 1.5–1.8 秒。
- **联系表**：从成片抽 12–24 帧，逐格看（第二节）。
- **事实复核**：片中出现的每个数字、日期和引语，对照底稿核一遍。

## 六、交付前

- `output/README.md` 写规格（时长、分辨率、帧率、LUFS）、重建命令、素材来源表。
- 旧版移到 `output/旧版/`，文件名加“第几稿”。
- 片子和录音不进任何 git 仓库；仓库里只有代码、文字和很小的每镜头配音（如果项目这样约定）。
- 报告写清楚核对过的（时间轴、响度、抽帧、识别核对）和没核对的（没人听过的部分）。
