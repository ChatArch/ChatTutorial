"""The commands as documented in docs/cli-tree.md, run against an example library."""

import json

from click.testing import CliRunner
from helpers import make_library

from chattutorial.cli import main


def run(*args):
    return CliRunner().invoke(main, list(args))


def test_init_then_check(tmp_path):
    r = run("init", str(tmp_path / "lib"))
    assert r.exit_code == 0, r.output
    r = run("check", "-L", str(tmp_path / "lib"))
    assert r.exit_code == 0, r.output
    assert "2 topics, 3 lessons (0 with video), 0 errors, 1 warnings" in r.output
    assert run("init", str(tmp_path / "lib")).exit_code != 0          # no overwrite without --force


def test_check_fails_on_errors_and_strict(tmp_path):
    root = make_library(tmp_path)
    assert run("check", "-L", str(root)).exit_code == 0
    (root / "media" / "welcome.mp4").unlink()
    r = run("check", "-L", str(root))
    assert r.exit_code == 1 and "not found in the media folders" in r.output


def test_check_without_config(tmp_path):
    r = run("check", "-L", str(tmp_path))
    assert r.exit_code != 0 and "no tutorial.yml" in r.output


def test_feedback_import_list_reply_done(tmp_path):
    root = make_library(tmp_path)
    review = tmp_path / "r.json"
    review.write_text(json.dumps({"comments": [{"id": "c1", "at": 4.5, "quote": "第二句，讲一个例子。", "body": "慢一点",
                                                "status": "open", "replies": []}]}), encoding="utf-8")
    r = run("feedback", "import", "welcome", str(review), "-L", str(root))
    assert r.exit_code == 0 and "imported 1, skipped 0" in r.output
    r = run("feedback", "list", "-L", str(root))
    assert "welcome c1 [open] 0:04  第二句，讲一个例子。" in r.output and "慢一点" in r.output
    r = run("feedback", "reply", "welcome", "c1", "改了", "--done", "-L", str(root))
    assert r.exit_code == 0 and "marked done" in r.output
    assert "0 comments" in run("feedback", "list", "-L", str(root)).output
    r = run("feedback", "list", "welcome", "--all", "-L", str(root))
    assert "[done]" in r.output and "↳ author: 改了" in r.output
    assert run("feedback", "done", "welcome", "c1", "--reopen", "-L", str(root)).exit_code == 0
    assert run("feedback", "reply", "welcome", "nope", "x", "-L", str(root)).exit_code != 0


def test_tree_lists_the_commands():
    r = run("--tree-brief")
    assert r.exit_code == 0
    for name in ("check", "serve", "init", "feedback", "import", "reply"):
        assert name in r.output


def test_user_commands(tmp_path):
    from click.testing import CliRunner

    from chattutorial.site.auth import Accounts
    from chattutorial.cli import main

    root = make_library(tmp_path)
    r = CliRunner().invoke(main, ["user", "add", "ed", "-L", str(root), "--password-stdin"], input="long-enough\n")
    assert r.exit_code == 0, r.output
    assert Accounts(root / ".chattutorial").verify("ed", "long-enough")
    assert not Accounts(root / ".chattutorial").verify("ed", "other-pass")
    assert CliRunner().invoke(main, ["user", "list", "-L", str(root)]).output == "ed\n"
    r = CliRunner().invoke(main, ["user", "add", "ed", "-L", str(root), "--password-stdin"], input="short\n")
    assert r.exit_code != 0
    assert CliRunner().invoke(main, ["user", "remove", "ed", "-L", str(root)]).exit_code == 0
    assert CliRunner().invoke(main, ["user", "list", "-L", str(root)]).output == ""
