"""CLI entrypoint for chattutorial."""

from __future__ import annotations

import click
from chatstyle import add_tree_option

from chattutorial import __version__
from chattutorial.site.cli import COMMANDS


@click.group(name="chattutorial")
@click.version_option(__version__, prog_name="chattutorial")
@add_tree_option(renderer_options={"root_name": "chattutorial"})
def main() -> None:
    """Build, check and serve video tutorials."""


for command in COMMANDS:
    main.add_command(command)


if __name__ == "__main__":
    main()
