# Python API

Import the functions from `chattutorial.library` and pass a `pathlib.Path` as the collection root.

| Object | Purpose | Result |
| --- | --- | --- |
| `create_tutorial(root, topic, slug, title, *, video=None)` | Create a lesson with an optional public video URL | `Tutorial` |
| `list_tutorials(root, *, topic=None)` | List every lesson or filter by exact topic | `list[Tutorial]` |
| `Tutorial` | Describe one lesson | Immutable record |

## Create a lesson and read the catalog

```python
from pathlib import Path
from chattutorial.library import create_tutorial, list_tutorials

root = Path("tutorials")
lesson = create_tutorial(root, "photo", "04-focus", "Focus on the rim of the cup")
print(lesson.path)

for item in list_tutorials(root, topic="photo"):
    print(item.title, item.path)
```

The first run creates `tutorials/photo/04-focus/README.md`. Call just `list_tutorials` on subsequent reads. A missing root or an unmatched topic returns an empty list.

## Read a lesson record

The `topic` and `slug` fields hold the topic and lesson folder names. The `title` comes from the first heading. The `video` field contains a URL string or `None`, and `path` is a `Path` pointing to the guide. After editing a file, read the catalog again to get updated records.

## Handle errors

- `FileExistsError` means the lesson folder already exists. Edit the guide or use a different slug.
- For `ValueError`, check the folder names, title, video URL and symbolic links.
- Other `OSError` exceptions can indicate a permissions issue or an unexpected folder layout.
