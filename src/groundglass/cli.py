"""Command-line interface for groundglass."""

from pathlib import Path

import typer

from groundglass import __version__

app = typer.Typer(
    name="groundglass",
    help="A local-first CMS for photographer portfolios.",
    no_args_is_help=True,
    invoke_without_command=True,
)

PROJECT_OPTION = typer.Option(Path("."), "--project")
JSON_OPTION = typer.Option(False, "--json")


@app.callback()
def cli(
    version: bool = typer.Option(
        False,
        "--version",
        help="Show the groundglass version and exit.",
        is_eager=True,
    ),
    project: Path = PROJECT_OPTION,
) -> None:
    """Groundglass command-line interface."""
    if version:
        typer.echo(__version__)
        raise typer.Exit()


@app.command()
def init(
    directory: str,
    demo: bool = False,
    project: Path = PROJECT_OPTION,
) -> None:
    """Create a new site project."""
    typer.echo(f"groundglass init is not implemented yet: {directory}")


@app.command()
def serve(
    port: int = 8765,
    no_browser: bool = False,
    project: Path = PROJECT_OPTION,
) -> None:
    """Run the local CMS server."""
    typer.echo(f"groundglass serve is not implemented yet (port {port})")


@app.command()
def build(
    out: str = "dist",
    clean: bool = False,
    base_url: str | None = None,
    project: Path = PROJECT_OPTION,
) -> None:
    """Build the static site."""
    typer.echo(f"groundglass build is not implemented yet: {out}")


@app.command()
def preview(
    port: int = 8766,
    project: Path = PROJECT_OPTION,
) -> None:
    """Serve a built static site."""
    typer.echo(f"groundglass preview is not implemented yet (port {port})")


@app.command()
def publish(
    dry_run: bool = False,
    no_check: bool = False,
    project: Path = PROJECT_OPTION,
) -> None:
    """Publish the static site."""
    typer.echo("groundglass publish is not implemented yet")


@app.command()
def check(
    strict: bool = False,
    json_output: bool = JSON_OPTION,
    project: Path = PROJECT_OPTION,
) -> None:
    """Validate project content and originals."""
    typer.echo("groundglass check is not implemented yet")


@app.command(name="import")
def import_photos(
    gallery_slug: str,
    directory: str,
    project: Path = PROJECT_OPTION,
) -> None:
    """Import JPEG files into a gallery."""
    typer.echo(
        "groundglass import is not implemented yet "
        f"(gallery {gallery_slug}, directory {directory})"
    )


def main() -> None:
    """Run the CLI."""
    app()
