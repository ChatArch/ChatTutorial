"""Command-line tools: Markdown lessons (``new``, ``list``) and the tutorial site (``chattutorial.site.cli``)."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path

import click
from chatstyle import (
    CommandField,
    CommandSchema,
    add_interactive_option,
    add_tree_option,
    resolve_command_inputs,
)

from chattutorial import __version__
from chattutorial.library import create_tutorial, list_tutorials
from chattutorial.site.cli import COMMANDS as SITE_COMMANDS


@click.group(name="chattutorial")
@click.version_option(__version__, prog_name="chattutorial")
@add_tree_option(renderer_options={"root_name": "chattutorial"})
def main() -> None:
    """Organize written and video tutorials by topic."""


root_option = click.option(
    "--root",
    type=click.Path(file_okay=False, path_type=Path),
    default="tutorials",
    show_default=True,
    help="Directory containing topic folders.",
)


@main.command()
@click.argument("topic", required=False)
@click.argument("slug", required=False)
@click.option("--title", help="Title for the first Markdown heading.")
@click.option("--video", metavar="URL", help="Public video link to include in the lesson.")
@root_option
@add_interactive_option
def new(
    topic: str | None,
    slug: str | None,
    title: str | None,
    video: str | None,
    root: Path,
    interactive: bool | None,
) -> None:
    """Create a lesson with a Markdown outline and a local media folder."""
    values = resolve_command_inputs(
        schema=CommandSchema("new", (
            CommandField("topic", "Topic", required=True),
            CommandField("slug", "Slug", required=True),
            CommandField("title", "Title", required=True),
        )),
        provided={"topic": topic, "slug": slug, "title": title},
        interactive=interactive,
        usage="chattutorial new TOPIC SLUG --title TEXT [--video URL]",
    )
    try:
        lesson = create_tutorial(root, **values, video=video)
    except FileExistsError as exc:
        raise click.ClickException(f"Already exists: {exc.filename}") from exc
    except (ValueError, OSError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(lesson.path)


@main.command("list")
@click.option("--topic", help="Restrict the list to one topic.")
@click.option("--json", "as_json", is_flag=True, help="Print a JSON array.")
@root_option
def show_lessons(topic: str | None, as_json: bool, root: Path) -> None:
    """List tutorials by topic and slug, including video links."""
    try:
        lessons = list_tutorials(root, topic=topic)
    except (ValueError, OSError) as exc:
        raise click.ClickException(str(exc)) from exc
    if as_json:
        click.echo(json.dumps([asdict(item) for item in lessons], ensure_ascii=False, default=str))
        return
    if not lessons:
        click.echo(f"No tutorials found in {root}. Try 'chattutorial new --help'.")
    for item in lessons:
        click.echo(f"{item.topic}/{item.slug}  {item.title}  {item.path}")
        if item.video:
            click.echo(f"  {item.video}")


for command in SITE_COMMANDS:
    main.add_command(command)


if __name__ == "__main__":
    main()
