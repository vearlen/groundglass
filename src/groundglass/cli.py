"""Command-line interface for groundglass."""

import json
from pathlib import Path

import typer

from groundglass import __version__
from groundglass.config import ProjectNotFoundError, check_project, find_project_root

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
    target = Path(directory).expanduser()
    if target.exists():
        if not target.is_dir():
            typer.echo(f"cannot initialize project: {target} is not a directory", err=True)
            raise typer.Exit(2)
        if any(target.iterdir()):
            typer.echo(f"cannot initialize project: {target} is not empty", err=True)
            raise typer.Exit(2)
    else:
        target.mkdir(parents=True)

    (target / "content" / "galleries" / "home").mkdir(parents=True)
    (target / "content" / "pages").mkdir(parents=True)
    (target / "assets").mkdir(parents=True)

    config = """# Site configuration. Contract: docs/contracts/rules.md
# schema_version: integer; currently supported: 1
schema_version: 1
title: My Photography
tagline: null
copyright: null
favicon: null
logo: null
home_gallery: home
menu: []
theme:
  name: default
  font: roboto
  colors:
    background: "#474747"
    text: "#f5f5f5"
    accent: "#ffffff"
slideshow:
  autoplay_seconds: 4
footer:
  show_credit: true
publish:
  strict: false
originals_dir: ./originals
image:
  sizes: [400, 800, 1600, 2500]
  quality: 82
  max_edge: 2500
deploy:
  repo: null
  branch: gh-pages
  base_url: /
  cname: null
"""
    (target / "groundglass.yaml").write_text(config, encoding="utf-8", newline="\n")
    gallery = """slug: home
folder: home
title: Home
description: null
published: true
view: slideshow
cover: null
photos: []
"""
    (target / "content" / "galleries" / "home" / "gallery.yaml").write_text(
        gallery,
        encoding="utf-8",
        newline="\n",
    )
    (target / ".gitignore").write_text(
        "originals/\n.cache/\ndist/\n",
        encoding="utf-8",
        newline="\n",
    )
    if demo:
        typer.echo("groundglass init --demo is not implemented yet")
    typer.echo(f"Initialized groundglass project at {target}")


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
    try:
        root = find_project_root(project)
    except ProjectNotFoundError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc

    issues = check_project(root)
    if json_output:
        typer.echo(
            json.dumps(
                [
                    {
                        "level": issue.level,
                        "file": issue.file,
                        "field": issue.field,
                        "message": issue.message,
                    }
                    for issue in issues
                ]
            )
        )
    else:
        for issue in issues:
            level = issue.level.upper()
            typer.echo(f"{level}: {issue}", err=True)
        errors = sum(issue.level == "error" for issue in issues)
        warnings = sum(issue.level == "warning" for issue in issues)
        typer.echo(f"{errors} errors, {warnings} warnings")

    error_count = sum(issue.level == "error" for issue in issues)
    warning_count = sum(issue.level == "warning" for issue in issues)
    if error_count or (strict and warning_count):
        raise typer.Exit(1)


@app.command(name="import")
def import_photos(
    gallery_slug: str,
    directory: str,
    project: Path = PROJECT_OPTION,
) -> None:
    """Import JPEG files into a gallery."""
    typer.echo(
        f"groundglass import is not implemented yet (gallery {gallery_slug}, directory {directory})"
    )


def main() -> None:
    """Run the CLI."""
    app()
