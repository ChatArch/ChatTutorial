from click.testing import CliRunner

from chattutorial import __version__
from chattutorial.cli import main


def test_version_option_reports_package_version():
    result = CliRunner().invoke(main, ["--version"])

    assert result.exit_code == 0
    assert f"chattutorial, version {__version__}" in result.output


def test_help_lists_shared_tree_options():
    result = CliRunner().invoke(main, ["--help"])

    assert result.exit_code == 0
    assert "--tree" in result.output
    assert "--tree-brief" in result.output


def test_tree_option_prints_registered_cli_tree():
    result = CliRunner().invoke(main, ["--tree"])

    assert result.exit_code == 0, result.output
    assert result.output.startswith("chattutorial\n")
    assert "├── --help" in result.output
    assert "├── --version" in result.output
    assert "├── --tree" in result.output
    assert "── --tree-brief" in result.output


def test_tree_brief_option_prints_registered_cli_tree():
    result = CliRunner().invoke(main, ["--tree-brief"])

    assert result.exit_code == 0, result.output
    assert result.output.startswith("chattutorial\n")
    assert "├── --tree" in result.output
    assert "── --tree-brief" in result.output


def test_tree_exposes_lesson_commands_and_brief_omits_parameters():
    runner = CliRunner()
    tree = runner.invoke(main, ["--tree"]).output
    brief = runner.invoke(main, ["--tree-brief"]).output
    for name in ("list", "new"):
        assert f"── {name} " in tree and f"── {name} " in brief
    for option in ("--title", "--root", "--topic", "--video", "--json"):
        assert option in tree and option not in brief


def test_tree_exposes_site_commands():
    brief = CliRunner().invoke(main, ["--tree-brief"]).output
    for name in ("check", "feedback", "init", "serve", "user"):
        assert f"── {name} " in brief
