# 自编教程

每个主题建一个目录，每篇教程用一个子目录。进入子目录就能在 GitHub 上阅读讲义。课程编号使用两位数字，例如 `01-light`、`02-angle`，便于按顺序浏览。

## 把一段录屏整理成一课

1. 从仓库根目录创建讲义。

   ```bash
   chattutorial new 剪辑 01-cut --title "剪掉录屏里的等待时间"
   ```

2. 打开 `tutorials/剪辑/01-cut/README.md`，写清准备工作、步骤和完成效果。在同一目录新建 `images/` 保存可公开的插图，例如用 `![剪切点](images/cut.png)` 插入截图。
3. 将原片和工程文件放入这一课的 `media/`。这些文件只在本地保留，请另行备份。
4. 视频公开后，在标题下单独放一行观看链接，按成片时间标出关键步骤。把下方示例换成实际地址和时间。

   ```markdown
   [观看视频](https://example.org/watch/cut)

   ## 视频章节

   - 00:00 预览剪辑效果
   - 00:18 标出等待区间
   - 01:05 拼接前后两段
   ```

5. 用 `chattutorial list --topic 剪辑` 核对标题和链接。提交前检查截图、链接和暂存文件，避免公开原片、临时签名及个人信息。

[命令行参考](https://arch.gh.wzhecnu.cn/ChatTutorial/cli-tree/) · [Python 接口](https://arch.gh.wzhecnu.cn/ChatTutorial/interface-tree/)
