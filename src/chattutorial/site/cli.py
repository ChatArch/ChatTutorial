"""The site commands: ``init``, ``check``, ``serve``, ``feedback …``, ``user …`` (registered in ``chattutorial.cli``)."""

from __future__ import annotations

import sys

import click

LIBRARY = click.option("-L", "--library", "library", default=".", show_default=True,
                       type=click.Path(file_okay=False), help="Tutorial library folder (contains tutorial.yml), or for check, serve and user a site folder (site.yml).")
MEDIA = click.option("--media", multiple=True, type=click.Path(file_okay=False),
                     help="Extra media folder, searched before the configured ones (repeatable).")


def _accounts(library: str):
    """The accounts of the site (or of the single library) in this folder."""
    from .auth import Accounts
    from .library import LibraryError
    from .shelf import load_shelf

    try:
        return Accounts(load_shelf(library).data_dir)
    except LibraryError as exc:
        raise click.ClickException(str(exc)) from exc


def _load(library: str, media: tuple[str, ...] = ()):
    from .library import LibraryError, load

    try:
        return load(library, media=list(media))
    except LibraryError as exc:
        raise click.ClickException(str(exc)) from exc


@click.command("init")
@click.argument("target", default=".", type=click.Path(file_okay=False))
@click.option("--force", is_flag=True, help="Overwrite an existing tutorial.yml and the example files.")
def init_cmd(target: str, force: bool) -> None:
    """Create an example library in TARGET."""
    from .scaffold import init

    try:
        files = init(target, force=force)
    except FileExistsError as exc:
        raise click.ClickException(f"{exc} (use --force to overwrite)") from exc
    click.echo(f"created {len(files)} files in {target}")


@click.command("check")
@LIBRARY
@MEDIA
@click.option("--tolerance", default=0.5, show_default=True, help="Allowed difference between duration and video length (s).")
@click.option("--strict", is_flag=True, help="Treat warnings as errors.")
def check_cmd(library: str, media: tuple[str, ...], tolerance: float, strict: bool) -> None:
    """Check the library's format, media files, durations and chapters."""
    from .book import Book, check_book
    from .check import check
    from .library import LibraryError
    from .shelf import load_shelf

    try:
        shelf = load_shelf(library)
        courses = {cid: shelf.course(cid, list(media)) for cid in shelf.courses}
    except LibraryError as exc:
        raise click.ClickException(str(exc)) from exc
    errors = 0
    for issue in shelf.issues:
        click.echo(str(issue))
        errors += 1
    for cid, course in courses.items():
        issues = check_book(course) if isinstance(course, Book) else check(course, tolerance=tolerance)
        prefix = "" if shelf.single else f"{cid}: "
        for issue in issues:
            click.echo(prefix + str(issue))
        bad = sum(1 for i in issues if i.level == "error" or strict)
        errors += bad
        if isinstance(course, Book):
            n = len(course.chapters(course.lang))
            click.echo(f"{prefix}{len(course.parts[course.lang])} parts, {n} chapters ({', '.join(course.langs)}), "
                       f"{bad} errors, {len(issues) - bad} warnings")
        else:
            with_video = sum(1 for ls in course.lessons.values() if ls.video and course.find_media(ls.video))
            click.echo(f"{prefix}{len(course.topics)} topics, {len(course.lessons)} lessons ({with_video} with video), "
                       f"{bad} errors, {len(issues) - bad} warnings")
    if errors:
        sys.exit(1)


@click.command("serve")
@LIBRARY
@MEDIA
@click.option("--host", default="127.0.0.1", show_default=True, help="Address to listen on.")
@click.option("--port", default=10387, show_default=True, type=int, help="Port to listen on.")
@click.option("--read-only", is_flag=True, help="No login, no edits: feedback is shown only.")
def serve_cmd(library: str, media: tuple[str, ...], host: str, port: int, read_only: bool) -> None:
    """Serve the site for a library."""
    from .library import LibraryError
    from .server import make_server

    try:
        server = make_server(library, host=host, port=port, media=list(media), read_only=read_only)
    except LibraryError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"chattutorial http://{host}:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


@click.group("feedback")
def feedback() -> None:
    """Read and answer sentence feedback."""


@feedback.command("list")
@click.argument("lesson", required=False)
@LIBRARY
@MEDIA
@click.option("--all", "show_all", is_flag=True, help="Include comments marked done.")
def feedback_list(lesson: str | None, library: str, media: tuple[str, ...], show_all: bool) -> None:
    """List open comments (of one LESSON, or of every lesson)."""
    from .feedback import FeedbackStore, place
    from .library import format_time
    from .media import read_srt

    lib = _load(library, media)
    store = FeedbackStore(lib.data_dir)
    ids = [lesson] if lesson else store.lessons()
    shown = 0
    for lid in ids:
        ls = lib.review_target(lid)
        if ls is None:
            raise click.ClickException(f"no such lesson: {lid}")
        cues = read_srt(lib.subtitles_of(ls))
        for c in store.load(lid)["comments"]:
            if c["status"] == "done" and not show_all:
                continue
            pos = place(c, cues)
            line = cues[pos["cue"]].text if pos["cue"] is not None and cues else ""
            click.echo(f"{lid} {c['id']} [{c['status']}] {format_time(pos['at'])}  {line}")
            if c.get("quote") and not pos["exact"]:
                note = "line edited" if pos["found"] else "line rewritten"
                click.echo(f"    ({note}; was: {c['quote']})")
            for text in c["body"].splitlines():
                click.echo(f"    {text}")
            for name in c.get("images", []):
                click.echo(f"    [image] {store.attachments(lid).folder / name}")
            for r in c.get("replies") or []:
                click.echo(f"    ↳ {r.get('who')}: {r.get('body')}")
                for name in r.get("images", []):
                    click.echo(f"      [image] {store.attachments(lid).folder / name}")
            shown += 1
    click.echo(f"{shown} comments")


@feedback.command("reply")
@click.argument("lesson")
@click.argument("comment_id")
@click.argument("text")
@LIBRARY
@click.option("--done", is_flag=True, help="Also mark the comment done.")
@click.option("--who", default="author", show_default=True, help="Name shown with the reply.")
def feedback_reply(lesson: str, comment_id: str, text: str, library: str, done: bool, who: str) -> None:
    """Reply to a comment (and optionally mark it done)."""
    from .feedback import FeedbackStore

    lib = _load(library)
    try:
        FeedbackStore(lib.data_dir).update(lesson, comment_id, reply=text, status="done" if done else None, who=who)
    except KeyError as exc:
        raise click.ClickException(f"no such comment: {comment_id}") from exc
    click.echo("replied" + (" and marked done" if done else ""))


@feedback.command("done")
@click.argument("lesson")
@click.argument("comment_id")
@LIBRARY
@click.option("--reopen", is_flag=True, help="Mark open again instead.")
def feedback_done(lesson: str, comment_id: str, library: str, reopen: bool) -> None:
    """Mark a comment done (or open again)."""
    from .feedback import FeedbackStore

    lib = _load(library)
    try:
        FeedbackStore(lib.data_dir).update(lesson, comment_id, status="open" if reopen else "done")
    except KeyError as exc:
        raise click.ClickException(f"no such comment: {comment_id}") from exc
    click.echo("open" if reopen else "done")


@feedback.command("import")
@click.argument("lesson")
@click.argument("source", type=click.Path(exists=True, dir_okay=False))
@LIBRARY
def feedback_import(lesson: str, source: str, library: str) -> None:
    """Merge a review JSON file (comments with at, quote, body, status, replies) into LESSON."""
    from .feedback import FeedbackStore, import_reviews

    lib = _load(library)
    if lesson not in lib.lessons:
        raise click.ClickException(f"no such lesson: {lesson}")
    added, skipped = import_reviews(FeedbackStore(lib.data_dir), lesson, source)
    click.echo(f"imported {added}, skipped {skipped}")


@click.group("user")
def user() -> None:
    """Accounts that may edit on the site (stored in the library's data folder)."""


@user.command("add")
@click.argument("name")
@LIBRARY
@click.option("--password-stdin", is_flag=True, help="Read the password from standard input instead of asking.")
def user_add(name: str, library: str, password_stdin: bool) -> None:
    """Add an account, or set a new password for it."""
    if password_stdin:
        password = sys.stdin.readline().rstrip("\n")
    else:
        password = click.prompt("Password", hide_input=True, confirmation_prompt=True)
    try:
        _accounts(library).set(name, password)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"account {name} saved")


@user.command("remove")
@click.argument("name")
@LIBRARY
def user_remove(name: str, library: str) -> None:
    """Remove an account."""
    if not _accounts(library).remove(name):
        raise click.ClickException(f"no account {name}")
    click.echo(f"account {name} removed")


@user.command("list")
@LIBRARY
def user_list(library: str) -> None:
    """List the accounts."""
    for name in sorted(_accounts(library).load()):
        click.echo(name)


COMMANDS = (init_cmd, check_cmd, serve_cmd, feedback, user)
