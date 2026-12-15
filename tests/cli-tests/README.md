# 命令行验收

用 `chattutorial new photo 01 --title "窗边光" -I` 新建讲义，然后用 `chattutorial list --topic photo --json` 核对标题和路径。重复创建必须失败。带 `--video` 的讲义还应包含章节时间。测试在独立目录完成，不会写入正式教程。
