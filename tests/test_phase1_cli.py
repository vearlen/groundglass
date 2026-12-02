"""Phase 1: `groundglass init` and `groundglass check`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from groundglass.cli import app
from groundglass.config import check_project, load_project
from tests.mutations import write_site

runner = CliRunner()


def _errors(root: Path) -> list:
    return [i for i in check_project(root) if i.level == "error"]


def test_init_creates_a_valid_project(tmp_path: Path) -> None:
    target = tmp_path / "my-site"

    result = runner.invoke(app, ["init", str(target)])

    assert result.exit_code == 0, result.output
    for name in ("groundglass.yaml", ".gitignore"):
        assert (target / name).is_file()
    for name in ("content/galleries", "content/pages", "assets"):
        assert (target / name).is_dir()
    assert _errors(target) == []


def test_init_writes_documented_defaults(tmp_path: Path) -> None:
    target = tmp_path / "my-site"
    runner.invoke(app, ["init", str(target)])

    project = load_project(target)

    assert project.config.schema_version == 1
    assert project.config.title == "My Photography"
    assert project.config.home_gallery == "home"
    assert project.galleries["home"].published is True
    assert project.config.image.sizes == [400, 800, 1600, 2500]
    assert project.config.image.max_edge == 2500
    assert project.config.image.quality == 82
    assert project.config.theme.font == "roboto"
    assert project.config.deploy.base_url == "/"
    assert project.config.deploy.branch == "gh-pages"
    assert project.config.menu == []


def test_init_gitignore_protects_private_and_generated_files(tmp_path: Path) -> None:
    target = tmp_path / "my-site"
    runner.invoke(app, ["init", str(target)])

    lines = {line.strip() for line in (target / ".gitignore").read_text().splitlines()}

    assert {"originals/", ".cache/", "dist/"} <= lines


def test_init_config_is_commented_for_humans(tmp_path: Path) -> None:
    target = tmp_path / "my-site"
    runner.invoke(app, ["init", str(target)])

    text = (target / "groundglass.yaml").read_text(encoding="utf-8")

    assert "#" in text


def test_init_accepts_an_existing_empty_directory(tmp_path: Path) -> None:
    target = tmp_path / "empty"
    target.mkdir()

    result = runner.invoke(app, ["init", str(target)])

    assert result.exit_code == 0, result.output
    assert (target / "groundglass.yaml").is_file()


def test_init_refuses_a_non_empty_directory_and_changes_nothing(tmp_path: Path) -> None:
    target = tmp_path / "busy"
    target.mkdir()
    (target / "notes.txt").write_text("keep me")

    result = runner.invoke(app, ["init", str(target)])

    assert result.exit_code == 2
    assert [p.name for p in target.iterdir()] == ["notes.txt"]
    assert (target / "notes.txt").read_text() == "keep me"


def test_check_passes_with_warnings_on_a_valid_site(site_copy: Path) -> None:
    result = runner.invoke(app, ["check", "--project", str(site_copy)])

    assert result.exit_code == 0, result.output
    assert "alt" in result.output


def test_check_strict_fails_on_warnings(site_copy: Path) -> None:
    result = runner.invoke(app, ["check", "--project", str(site_copy), "--strict"])

    assert result.exit_code == 1


def test_check_reports_errors_with_exit_code_1(tmp_path: Path, site_dict: dict[str, Any]) -> None:
    site_dict["config"]["colour"] = "red"
    root = write_site(site_dict, tmp_path / "broken")

    result = runner.invoke(app, ["check", "--project", str(root)])

    assert result.exit_code == 1
    assert "groundglass.yaml: colour:" in result.output
    assert "unknown key" in result.output


def test_check_json_output_is_machine_readable(site_copy: Path) -> None:
    result = runner.invoke(app, ["check", "--project", str(site_copy), "--json"])

    assert result.exit_code == 0, result.output
    issues = json.loads(result.stdout)
    assert isinstance(issues, list)
    assert issues
    assert set(issues[0]) == {"level", "file", "field", "message"}
    assert {i["level"] for i in issues} == {"warning"}


def test_check_outside_a_project_is_a_usage_error(tmp_path: Path) -> None:
    result = runner.invoke(app, ["check", "--project", str(tmp_path)])

    assert result.exit_code == 2


def test_check_finds_the_project_from_a_subdirectory(
    site_copy: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(site_copy / "content" / "galleries")

    result = runner.invoke(app, ["check"])

    assert result.exit_code == 0, result.output
