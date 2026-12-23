# 做视频的脚本

这些脚本不依赖某一种画面引擎，只认两份文件：`sentences.jsonl`（送合成的句子）和 `schedule.json`（镜头和句子的时间），格式见 [`../README.md`](../README.md)。它们不属于 `chattutorial` 包，直接用 `python3 skills/scripts/<名字>.py` 运行。

需要：Python 3.10+，ffmpeg（带 libx264、libopus、loudnorm 和 ebur128）。音频和成片的检查还要 numpy。识别核对那台机器要 faster-whisper、funasr、pypinyin。

## 本机的值

全部从环境变量读，或者从仓库外的文件读：默认 `~/.config/chattutorial/film.env`，`FILM_ENV` 可以指到别的文件。已经设在环境里的变量优先。模板是 [`film.env.example`](film.env.example)；填好的那份不要放进任何仓库。

| 变量 | 谁用 | 是什么 |
|---|---|---|
| `FFMPEG` | 全部 | ffmpeg 的位置；不设就用 PATH 上的，或 imageio-ffmpeg 自带的 |
| `FILM_TTS_CMD` | `synth_takes.py` | 语音合成命令模板，`{text_file}` 或 `{text}`，以及 `{out}` 会被填入；不经过 shell |
| `FILM_TTS_PARALLEL`、`FILM_TTS_RETRY_WAIT` | `synth_takes.py` | 同时调用几次（单模型服务用 1）；繁忙时隔几秒再问 |
| `LISTEN_HOST`、`LISTEN_DIR`、`LISTEN_DEVICE` | `listen/run.sh` | 识别模型所在机器（ssh 目标，`local` 就是本机）、那边的目录、`cpu` 表示不用 GPU |
| `TUTORIAL_HOST`、`TUTORIAL_DIR`、`TUTORIAL_MEDIA`、`TUTORIAL_FILMS`、`TUTORIAL_SERVICE`、`TUTORIAL_URL` | `place_course.sh`、`site_check.py` | 网站服务器、站点目录、片库目录、本机片库、服务名、公开地址 |

## 脚本

| 脚本 | 做什么 |
|---|---|
| [`polyphones.py`](polyphones.py) | 合成前：按上下文规则列出语音常读错的多音字；套用共享读音表（`--lexicon`）；`--apply` 打印改写后的送合成文字 |
| [`synth_takes.py`](synth_takes.py) | `synth` 每句几遍录音，按原文哈希缓存；`verify` 零错配；`pick` 按停顿打分选一遍；`pin` 写入人或识别核对选定的一遍；`shape` 整形并转 48 kHz；`estimate` 按字数估计时长 |
| [`check_pauses.py`](check_pauses.py) | 合成后：每句里漏停的标点 `[--]`、无标点处的长停顿，以及成片里超过 2.5 秒没有解说的地方 |
| [`listen/clips.py`](listen/clips.py) | 切出每一遍录音或成片里每一句的声音，给识别器 |
| [`listen/run.sh`](listen/run.sh) | 把切好的声音送到识别模型那里，两个模型各听一遍，取回 `misread.txt`、`rank.jsonl`、`picks.json`（[`job.sh`](listen/job.sh)、[`recognise.py`](listen/recognise.py)、[`rank.py`](listen/rank.py) 在那边运行；[`send.py`](listen/send.py) 分几条连接传文件并核对 sha256） |
| [`captions.py`](captions.py) | 由时间表写双语 SRT（按倍速和封面换算）；检查 SRT：重叠、空行、超出片长、行太长、显示太短 |
| [`loudnorm.py`](loudnorm.py) | 两遍 loudnorm（画面直接拷贝、加 faststart），再读出响度和真峰值 |
| [`check_film.py`](check_film.py) | 成片：格式、faststart、响度、真峰值、最安静的时刻；有时间表时核对总长和每处切换 |
| [`frame_sheet.py`](frame_sheet.py) | 从成片抽帧拼联系表：均匀、每隔几秒、指定时刻，或每个镜头的几个位置 |
| [`repo_snapshot.py`](repo_snapshot.py) | 从 git 的一个固定提交读出目录、Markdown（转成可画的块）和代码，给画面里的仓库窗口 |
| [`place_course.sh`](place_course.sh) | 定点放置一门课到运行中的网站：先预演，`--apply` 才做；不碰服务器的数据目录，改 `site.yml` 前留备份 |
| [`site_check.py`](site_check.py) | 从外面检查网站上的每一课：分段请求、封面、字幕条数、与本机片库逐段比对、没登录时不泄露校对数据 |

## 一支片子从头到尾

```bash
S=skills/scripts W=<工作目录>
python3 $S/polyphones.py --jsonl $W/sentences.jsonl --lexicon <读音表.tsv>
python3 $S/synth_takes.py synth  $W/sentences.jsonl $W/playground/takes --takes 3
python3 $S/synth_takes.py verify $W/sentences.jsonl $W/playground/takes
python3 $S/synth_takes.py pick   $W/sentences.jsonl $W/playground/takes
python3 $S/listen/clips.py takes $W/sentences.jsonl $W/playground/takes $W/playground/listen/takes
sh      $S/listen/run.sh $W/playground/listen/takes
python3 $S/synth_takes.py pin    $W/playground/takes $W/playground/listen/takes/picks.json
python3 $S/synth_takes.py pick   $W/sentences.jsonl $W/playground/takes
python3 $S/synth_takes.py shape  $W/sentences.jsonl $W/playground/takes $W/playground/clips
python3 $S/check_pauses.py $W/sentences.jsonl $W/playground/clips
#   …由 clips/durations.json 排出 schedule.json，录画面、混音（你的画面引擎）…
python3 $S/loudnorm.py $W/playground/raw.mov $W/output/片名.mp4
python3 $S/captions.py srt $W/schedule.json $W/output/片名.srt --cover 0.2
python3 $S/check_film.py $W/output/片名.mp4 --schedule $W/schedule.json --cover 0.2
python3 $S/captions.py check $W/output/片名.srt --film $W/output/片名.mp4
python3 $S/frame_sheet.py $W/output/片名.mp4 $W/playground/sheets/final.png --count 24
```

## 没有放进来的

- 画面引擎本身（网页幻灯片、录制器、混音和配乐合成）：它和每个系列的分镜写法绑在一起，留在片子的源码仓库里。这里的 skill 写了它要满足的约定（每帧是时间的纯函数、元素钉在词上、数字现场算）。
- 成片里只换一句的工具：它要重做那个项目自己的混音，并逐个替换 AAC 数据包，离不开项目的混音代码。做法写在 [`../narration-voice/SKILL.md`](../narration-voice/SKILL.md) 第三节。
- 批次用的排队、合并脚本：和那一批的目录结构绑在一起。规矩写在 [`../film-workflow/SKILL.md`](../film-workflow/SKILL.md) 第五节。
