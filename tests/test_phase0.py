"""Phase 0 scaffold smoke tests."""

from typer.testing import CliRunner

from groundglass import __version__
from groundglass.cli import app

runner = CliRunner()


def test_package_version() -> None:
    assert __version__ == "0.1.0"


def test_cli_lists_phase_zero_commands() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "init" in result.stdout
    assert "serve" in result.stdout
    assert "build" in result.stdout
    assert "preview" in result.stdout
    assert "publish" in result.stdout
    assert "check" in result.stdout
    assert "import" in result.stdout


def test_cli_version() -> None:
    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert __version__ in result.stdout
