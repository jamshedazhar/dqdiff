import typer

from dqdiff import __version__

app = typer.Typer(add_completion=False, no_args_is_help=True)


def _show_version(value: bool) -> None:
    if value:
        typer.echo(f"dqdiff {__version__}")
        raise typer.Exit()


@app.callback()
def root(
    version: bool = typer.Option(
        False,
        "--version",
        callback=_show_version,
        is_eager=True,
        help="Show version.",
    ),
) -> None:
    pass


def main() -> None:
    app()
