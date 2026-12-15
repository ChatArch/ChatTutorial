# 教程与素材管理

先是一课一个文件夹的图文教程，后面是[教程网站](#site)。

## 图文教程

| 想做什么 | 操作 | 结果 |
| --- | --- | --- |
| 新建图文教程 | `chattutorial new photo 02-angle --title "换个角度拍杯子"` | 生成讲义和本地素材目录，已有目录不会被覆盖 |
| 为教程配视频 | 新建时加 `--video` | 讲义中增加观看链接和章节时间点模板 |
| 修改课名 | 编辑 `README.md` 的首行标题 | 下次查询时直接读取新标题 |
| 按主题查找 | `chattutorial list --topic photo` | 只显示该主题下的教程 |
| 导出清单 | `chattutorial list --json > lessons.json` | 保存当前快照，改稿后可重新导出 |

### 文件怎么放

```text
tutorials/
└── photo/
    └── 02-angle/
        ├── README.md
        └── media/
```

主题和教程目录名以字母、中文或数字开头，后面还可用连字符和下划线。按目录名排序时，`01-light`、`02-angle` 这样的编号能保留授课顺序。每份讲义的第一行要用 `# 课名`，否则清单会跳过这份文件。

### 管理视频和原片 { #video }

录制完成后，把原片放进该课的 `media/`。有了公开视频地址，可以在讲义标题下单独写一行观看链接。将示例地址和时间换成实际内容，保留链接文字“观看视频”，清单会读取第一条符合格式的链接。

```markdown
[观看视频](https://example.org/videos/angle)

## 视频章节

- 00:00 固定杯子和光源
- 00:35 对比平拍和俯拍
```

ChatTutorial 在本地检查 HTTP 或 HTTPS 地址的格式，不会联网验证播放、托管、上传或下载视频。提交前检查链接中是否含有临时签名或私人访问参数。

!!! note "原片和公开插图"
    新建教程时，工具会在 `media/` 中写入 `.gitignore`，防止原片被普通的 Git 操作加入提交。公开前仍要检查待提交文件。要和读者分享的插图可以保存在讲义旁的 `images/`，再用相对路径引用。

## 教程网站 { #site }

| 能力 | 入口 | Python 模块 |
| --- | --- | --- |
| 教程库格式：专题、课、总配置、本机覆盖 | [教程库格式](library-format.md) | `chattutorial.site.library` |
| 示例库 | `chattutorial init` | `chattutorial.site.scaffold` |
| 检查格式、视频、时长、字幕、时间点和标签 | `chattutorial check` | `chattutorial.site.check` |
| 课程首页（介绍、按单元的大纲、学习进度）、课页（播放、逐句跳转、练习、下一课） | `chattutorial serve` | `chattutorial.site.server` |
| 标签组和词表，按标签找课的索引页 | `tutorial.yml` 的 `tags` | `chattutorial.site.library` |
| 逐句意见：提、回复、已处理、按原句找回位置、导入 | 课页，`chattutorial feedback …` | `chattutorial.site.feedback` |
| 校对页：状态、筛选、没处理的意见（登录后） | 网站上的“校对” | `chattutorial.site.server` |
| 看片结论和本地留言 | 课页 | `chattutorial.site.notes` |
| 改用 ChatComment 留言，每课一个讨论串 | `tutorial.yml` 的 `comments` | |
| 登录后才能编辑：自己的账号，或登录网关 | `chattutorial user …`，`tutorial.yml` 的 `login` | `chattutorial.site.auth` |

网站不转码视频，也不读取 `new` 建的图文教程。登录后的账号权限相同，不分角色。
