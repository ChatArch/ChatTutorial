'''Exercise the optional recipe, not future business commands.'''

import runpy
from pathlib import Path

from click.testing import CliRunner
import chatstyle.core.interactive as interactive_core


def _example():
    path = Path(__file__).resolve().parents[1] / "examples" / "interactive_input.py"
    return runpy.run_path(str(path))["example"]


def test_complete_no_prompt_args_execute_normally():
    result = CliRunner().invoke(_example(), ["demo", "-I"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "demo"


def test_missing_no_prompt_args_fail_fast():
    result = CliRunner().invoke(_example(), ["-I"])
    assert result.exit_code != 0
    assert "Missing required value: resource" in result.output


def test_forced_prompt_needs_tty(monkeypatch):
    monkeypatch.setattr(interactive_core, "is_interactive_available", lambda: False)
    result = CliRunner().invoke(_example(), ["-i"])
    assert result.exit_code != 0
    assert "no TTY" in result.output


def test_missing_arg_can_auto_prompt_on_tty(monkeypatch):
    monkeypatch.setattr(interactive_core, "is_interactive_available", lambda: True)
    result = CliRunner().invoke(_example(), [], input="demo\n")
    assert result.exit_code == 0, result.output
    assert "Resource" in result.output
    assert result.output.strip().endswith("demo")


def test_auto_prompt_env_toggle(monkeypatch):
    monkeypatch.setattr(interactive_core, "is_interactive_available", lambda: True)
    result = CliRunner().invoke(_example(), [], env={"CHATARCH_AUTO_PROMPT": "0"})
    assert result.exit_code != 0
    assert "Missing required value: resource" in result.output
