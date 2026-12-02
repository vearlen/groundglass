"""Phase 0 acceptance: the repository skeleton exists and the tooling is wired.

These tests fail on a fresh checkout and describe what Phase 0 must create.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any

import pytest

COMMANDS = ["init", "serve", "build", "preview", "publish", "check", "import"]
MODULES = [
    "__init__.py",
    "__main__.py",
    "cli.py",
    "config.py",
    "models.py",
    "storage.py",
    "slugs.py",
    "images.py",
    "build.py",
    "publish.py",
    "cms/__init__.py",
]
# Allowed runtime and dev dependencies (PLAN.md section 3). Adding one needs approval.
ALLOWED_DEPENDENCIES = {
    "fastapi",
    "uvicorn",
    "python-multipart",
    "jinja2",
    "pillow",
    "markdown-it-py",
    "ruamel.yaml",
    "pydantic",
    "python-slugify",
    "send2trash",
    "typer",
    "pytest",
    "httpx",
    "ruff",
    "playwright",
}
GITIGNORE_ENTRIES = [
    ".cache/",
    "dist/",
    "originals/",
    "manual/",
    "docs/spec/source/",
    "docs/design/",
    ".venv/",
    "__pycache__/",
]


def _pyproject(root: Path) -> dict[str, Any]:
    path = root / "pyproject.toml"
    assert path.is_file(), "pyproject.toml is missing"
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _normalize(requirement: str) -> str:
    name = re.match(r"^[A-Za-z0-9_.-]+", requirement.strip())
    assert name, f"cannot parse requirement '{requirement}'"
    return name.group(0).lower().replace("_", "-")


def test_package_is_importable() -> None:
    import groundglass

    assert isinstance(groundglass.__version__, str)
    assert groundglass.__version__


@pytest.mark.parametrize("module", MODULES)
def test_module_exists(root: Path, module: str) -> None:
    assert (root / "src" / "groundglass" / module).is_file()


def test_cli_version_and_commands() -> None:
    from typer.testing import CliRunner

    import groundglass
    from groundglass.cli import app

    runner = CliRunner()
    version = runner.invoke(app, ["--version"])
    assert version.exit_code == 0
    assert groundglass.__version__ in version.output

    helptext = runner.invoke(app, ["--help"])
    assert helptext.exit_code == 0
    for command in COMMANDS:
        assert command in helptext.output, f"command '{command}' missing from --help"


def test_pyproject_metadata_and_tooling(root: Path) -> None:
    data = _pyproject(root)
    project = data["project"]
    assert project["name"] == "groundglass"
    assert project["requires-python"].startswith(">=3.11")
    assert project["scripts"]["groundglass"] == "groundglass.cli:app"
    assert "ruff" in data.get("tool", {}), "[tool.ruff] is missing"
    assert "pytest" in data.get("tool", {}), "[tool.pytest.ini_options] is missing"
    dev = project.get("optional-dependencies", {}).get("dev", [])
    assert {"pytest", "ruff"} <= {_normalize(r) for r in dev}


def test_dependencies_are_on_the_allowlist(root: Path) -> None:
    project = _pyproject(root)["project"]
    requirements = list(project.get("dependencies", []))
    for group in project.get("optional-dependencies", {}).values():
        requirements.extend(group)
    unexpected = {_normalize(r) for r in requirements} - ALLOWED_DEPENDENCIES
    assert not unexpected, f"dependencies not in PLAN.md section 3: {sorted(unexpected)}"


def test_gitignore_protects_private_and_generated_files(root: Path) -> None:
    path = root / ".gitignore"
    assert path.is_file(), ".gitignore is missing"
    lines = {line.strip() for line in path.read_text(encoding="utf-8").splitlines()}
    missing = [entry for entry in GITIGNORE_ENTRIES if entry not in lines]
    assert not missing, f".gitignore lacks: {missing}"


def test_ci_workflow_runs_ruff_and_pytest(root: Path) -> None:
    workflow = root / ".github" / "workflows" / "ci.yml"
    assert workflow.is_file(), ".github/workflows/ci.yml is missing"
    text = workflow.read_text(encoding="utf-8")
    assert "ruff" in text
    assert "pytest" in text


@pytest.mark.parametrize("name", ["PLAN.md", "README.md", ".github/copilot-instructions.md"])
def test_project_documents_exist(root: Path, name: str) -> None:
    path = root / name
    assert path.is_file(), f"{name} is missing"
    assert path.read_text(encoding="utf-8").strip()


def test_copilot_instructions_point_to_contracts(root: Path) -> None:
    text = (root / ".github" / "copilot-instructions.md").read_text(encoding="utf-8")
    assert "docs/contracts" in text
    assert "PLAN.md" in text
