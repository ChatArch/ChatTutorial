from pathlib import Path

import pytest

from chattutorial.library import Tutorial, create_tutorial, list_tutorials


def test_text_only_and_duplicate(tmp_path: Path):
    root = tmp_path / "tutorials"
    assert list_tutorials(root) == []
    assert not root.exists()
    item = create_tutorial(root, "摄影", "01-光圈_练习", "  理解光圈  ")
    path = root / "摄影" / "01-光圈_练习" / "README.md"
    assert item == Tutorial("摄影", "01-光圈_练习", "理解光圈", None, path)
    assert (path.parent / "media").is_dir()
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# 理解光圈\n")
    assert "观看视频" not in text and "## 练习" in text
    with pytest.raises(FileExistsError):
        create_tutorial(root, item.topic, item.slug, "重复")
    assert path.read_text(encoding="utf-8") == text
    assert list_tutorials(root) == [item]


def test_video_and_editing(tmp_path: Path):
    video = "https://www.example.com/watch?id=42&t=1#chapter"
    item = create_tutorial(tmp_path, "python", "hello", "第一课", video=video)
    text = item.path.read_text(encoding="utf-8")
    assert f"[观看视频]({video})" in text and "00:00" in text
    assert list_tutorials(tmp_path) == [item]
    updated = "http://example.com/新课"
    item.path.write_text(f"# 新标题\n\n[观看视频]({updated})\n", encoding="utf-8")
    assert list_tutorials(tmp_path) == [Tutorial("python", "hello", "新标题", updated, item.path)]


def test_sort_filter_and_ignore_non_lessons(tmp_path: Path):
    b = create_tutorial(tmp_path, "b", "x", "B")
    two = create_tutorial(tmp_path, "a", "02", "A2")
    one = create_tutorial(tmp_path, "a", "01", "A1")
    (tmp_path / "a" / "notes").mkdir()
    (tmp_path / "a" / "notes" / "README.md").write_text("notes", encoding="utf-8")
    assert list_tutorials(tmp_path) == [one, two, b]
    assert list_tutorials(tmp_path, topic="a") == [one, two]
    assert list_tutorials(tmp_path, topic="missing") == []


@pytest.mark.parametrize("bad", ["", ".", "..", "../abc", "/abs", "a/b", "a\\b", ".git", "a b"])
def test_invalid_names(tmp_path: Path, bad: str):
    with pytest.raises(ValueError):
        create_tutorial(tmp_path, bad, "ok", "标题")
    with pytest.raises(ValueError):
        create_tutorial(tmp_path, "ok", bad, "标题")
    with pytest.raises(ValueError):
        list_tutorials(tmp_path, topic=bad)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("title", ["", " ", "标题\n## 下一行", "\r标题"])
def test_invalid_title(tmp_path: Path, title: str):
    with pytest.raises(ValueError):
        create_tutorial(tmp_path, "a", "b", title)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("url", [
    "", "file:///home/video.mp4", "https:///watch", "https://user:pass@example.com",
    "https://localhost", "http://127.0.0.1", "http://[::1]", "http://192.168.1.10",
    "https://host.local", "https://example.com:99999", "https://example.com/1 2",
    "https://example.com/1)\n# title", "https://example.com/)![image](x",
])
def test_invalid_video(tmp_path: Path, url: str):
    with pytest.raises(ValueError):
        create_tutorial(tmp_path, "a", "b", "标题", video=url)
    assert not list(tmp_path.iterdir())


def test_symlinks_never_supply_lessons_or_receive_writes(tmp_path: Path):
    root = tmp_path / "tutorials"
    target = create_tutorial(tmp_path / "outside", "a", "b", "外部")
    linked_root = tmp_path / "linked"
    linked_root.symlink_to(tmp_path / "outside", target_is_directory=True)
    with pytest.raises(ValueError):
        create_tutorial(linked_root, "a", "new", "标题")
    with pytest.raises(ValueError):
        list_tutorials(linked_root)
    (root / "ok" / "other").mkdir(parents=True)
    (root / "a").symlink_to(target.path.parent.parent, target_is_directory=True)
    (root / "ok" / "b").symlink_to(target.path.parent, target_is_directory=True)
    (root / "ok" / "other" / "README.md").symlink_to(target.path)
    with pytest.raises(ValueError):
        create_tutorial(root, "a", "new", "标题")
    with pytest.raises(FileExistsError):
        create_tutorial(root, "ok", "b", "标题")
    assert list_tutorials(root) == []
    assert list_tutorials(tmp_path / "outside") == [target]


def test_media_is_ignored_outside_the_source_repo(tmp_path: Path):
    import subprocess

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    lesson = create_tutorial(tmp_path, "photo", "demo", "演示")
    clip = lesson.path.parent / "media" / "raw.mov"
    clip.touch()
    subprocess.run(["git", "check-ignore", "-q", str(clip)], cwd=tmp_path, check=True)
    assert subprocess.run(
        ["git", "check-ignore", "-q", str(lesson.path)], cwd=tmp_path
    ).returncode == 1


def test_invalid_edited_link_identifies_the_guide_without_echoing_url(tmp_path: Path):
    item = create_tutorial(tmp_path, "photo", "demo", "演示")
    item.path.write_text("# 演示\n\n[观看视频](file:///private.mov)\n", encoding="utf-8")
    with pytest.raises(ValueError) as error:
        list_tutorials(tmp_path)
    assert str(item.path) in str(error.value)
    assert "private.mov" not in str(error.value)
