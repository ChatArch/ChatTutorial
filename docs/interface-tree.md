# Python 接口

从 `chattutorial.library` 导入函数，用 `pathlib.Path` 指定教程根目录。

| 对象 | 用途 | 返回值 |
| --- | --- | --- |
| `create_tutorial(root, topic, slug, title, *, video=None)` | 创建一课，可用 `video` 指定公开视频地址 | `Tutorial` |
| `list_tutorials(root, *, topic=None)` | 读取全部教程，或按主题精确筛选 | `list[Tutorial]` |
| `Tutorial` | 保存单课信息 | 只读记录 |

## 创建一课并读取清单

```python
from pathlib import Path
from chattutorial.library import create_tutorial, list_tutorials

root = Path("tutorials")
lesson = create_tutorial(root, "photo", "04-focus", "对焦在杯沿")
print(lesson.path)

for item in list_tutorials(root, topic="photo"):
    print(item.title, item.path)
```

首次运行会创建 `tutorials/photo/04-focus/README.md`。再次读取时只需调用 `list_tutorials`。目录不存在或筛选无匹配时，返回空列表。

## 读取单课信息

`topic` 和 `slug` 分别是主题目录名和教程目录名。`title` 是讲义首行的课名，`video` 是视频地址字符串或 `None`，`path` 是指向讲义的 `Path` 对象。编辑文件后，重新读取清单以获得新记录。

## 处理异常

- `FileExistsError` 表示目标目录已存在。编辑现有讲义，或给新课换一个目录名。
- `ValueError` 表示需要检查目录名、标题、视频地址或符号链接。
- 其他 `OSError` 可能与文件权限或目录结构有关。
