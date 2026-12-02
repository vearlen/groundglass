# groundglass

groundglass is a local-first CMS for photographer portfolios. It manages a
photographer's galleries and pages, generates a static website, and publishes
it to GitHub Pages. Original images stay on the local machine.

## Requirements

- Python 3.11 or newer
- Git

## Installation

```shell
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Usage

```shell
groundglass --help
groundglass init my-site
groundglass check --project my-site
groundglass build --project my-site
groundglass preview --project my-site
groundglass publish --project my-site
```

The project configuration is `groundglass.yaml`. Run commands from inside a
site project or pass `--project DIR` explicitly.

## Repository layout

```text
src/groundglass/       Python package and future CMS/theme implementation
docs/contracts/        Frozen project formats and behavior contracts
tests/                 Test suite
```

## Backup

The `originals/` directory contains local source photos and is intentionally
not committed or published. Back it up separately. groundglass only copies
source files into the project originals directory; it never moves or modifies
the source files supplied by the user.
