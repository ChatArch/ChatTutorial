# Development Guide

## CLI Rules

- Use `chatstyle>=0.2.1,<0.3.0` and `chatenv>=0.2.11,<0.3.0` as the canonical CLI interaction runtime.
- Use `add_tree_option()` for shared `--tree` / `--tree-brief` flags and `render_click_tree()` for programmatic Click-tree readback.
- Prefer `CommandSchema`, `CommandField`, `add_interactive_option()`, and `resolve_command_inputs()` for new commands.
- In commands opting into ChatStyle input resolution, missing recoverable args can auto-prompt on a TTY.
- `-i` forces prompting; `-I` disables prompting and fails fast only when required input is missing.
- `examples/interactive_input.py` is an optional runnable recipe for recoverable inputs; do not add prompts to unrelated commands.
- `-I` only disables prompts; use a separate `--dry-run` for preview-only behavior.
- Prompt defaults must match actual execution defaults.
- Sensitive values must stay masked in prompts and summaries.
- Prefer lazy imports in CLI wiring and keep implementation imports local when possible.

## Docs and Tests

- Use doc-first CLI testing.
- Put real CLI coverage under `tests/cli-tests/`.
- Put mock/fake CLI coverage under `tests/mock-cli-tests/`.
- Keep `README.md`, `docs/`, and `CHANGELOG.md` in sync with user-facing changes.

## Automation

- Keep automation small and reviewable.
- Prefer commands that can run in CI without interactive prompts.
- Ensure generated defaults are safe for local development.

## Local checks

```bash
python -m pip install -e ".[dev,docs]"
python -m pytest -q
chattutorial --tree
chattutorial --tree-brief
mkdocs build --strict
python -m build
python -m twine check dist/*
```

Run the tests with Git on the PATH. The media test uses a temporary Git repository to check which files would be staged. Keep personal lessons outside test fixtures.
