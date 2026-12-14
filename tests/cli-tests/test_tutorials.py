import json
from pathlib import Path

from click.testing import CliRunner

from chattutorial.cli import main


def test_video_roundtrip_and_filter(tmp_path):
    cli = CliRunner()
    url = "https://example.org/watch?v=7"
    root = tmp_path / "my-lessons"
    common = ["--root", str(root)]
    new = ["new", "剪辑", "01", "--title", "音画同步", "--video", url, "-I", *common]
    result = cli.invoke(main, new)
    assert result.exit_code == 0, result.output
    lesson = root / "剪辑/01/README.md"
    assert Path(result.output.strip()) == lesson
    assert (lesson.parent / "media").is_dir()
    assert "00:00" in lesson.read_text(encoding="utf-8")
    assert cli.invoke(main, new).exit_code != 0
    assert "音画同步" in cli.invoke(main, ["list", *common]).output
    result = cli.invoke(main, ["list", "--topic", "剪辑", "--json", *common])
    assert json.loads(result.output) == [
        dict(topic="剪辑", slug="01", title="音画同步", video=url, path=str(lesson))
    ]
    result = cli.invoke(main, ["list", "--topic", "摄影", "--json", *common])
    assert json.loads(result.output) == []


def test_default_directory_and_missing_title(tmp_path, monkeypatch):
    cli = CliRunner()
    monkeypatch.chdir(tmp_path)
    assert cli.invoke(main, ["new", "python", "hello", "-I"]).exit_code != 0
    assert not Path("tutorials").exists()
    result = cli.invoke(main, ["new", "python", "hello", "--title", "你好"])
    assert result.exit_code == 0, result.output
    lesson = Path("tutorials/python/hello/README.md")
    assert "视频" not in lesson.read_text(encoding="utf-8")
    lesson.write_text("# 修改后的标题\n", encoding="utf-8")
    assert "修改后的标题" in cli.invoke(main, ["list"]).output


def test_invalid_input_does_not_create_lesson(tmp_path):
    cli = CliRunner()
    args = ["new", "python", "../escape", "--title", "Unsafe", "--root", str(tmp_path)]
    result = cli.invoke(main, args)
    assert result.exit_code != 0 and "Error" in result.output
    assert not list(tmp_path.iterdir())
