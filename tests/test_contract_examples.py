"""Phase 0: the contract documents and the example site are valid and the rules bite."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from tests.contract_checker import check_site, load_site, warn_site
from tests.mutations import MUTATIONS, Mutation

CONTRACT_FILES = ["README.md", "layout.md", "cli.md", "rules.md"]


@pytest.mark.parametrize("name", CONTRACT_FILES)
def test_contract_documents_exist(root: Path, name: str) -> None:
    path = root / "docs" / "contracts" / name
    assert path.is_file(), f"missing contract document: {path}"
    assert path.read_text(encoding="utf-8").strip()


def test_example_site_has_no_errors(example_site_dir: Path) -> None:
    assert check_site(load_site(example_site_dir)) == []


def test_example_site_warnings_are_exactly_the_documented_one(example_site_dir: Path) -> None:
    warnings = warn_site(load_site(example_site_dir))
    assert warnings == ["gallery 'harbour': photos[1]: empty alt text"]


@pytest.mark.parametrize(("name", "mutate", "expected"), MUTATIONS, ids=[m[0] for m in MUTATIONS])
def test_rule_catches_mistake(
    example_site_dir: Path, name: str, mutate: Mutation, expected: str
) -> None:
    site = copy.deepcopy(load_site(example_site_dir))
    mutate(site)
    errors = check_site(site)
    assert any(expected in e for e in errors), f"{name}: expected '{expected}' in {errors}"


def test_example_site_contains_no_personal_data(example_site_dir: Path) -> None:
    forbidden = ["/Users/", "/home/", "C:\\Users", "@gmail.com", "@outlook.com"]
    for file in example_site_dir.rglob("*"):
        if file.is_file() and file.suffix in {".yaml", ".yml", ".md"}:
            text = file.read_text(encoding="utf-8")
            for marker in forbidden:
                assert marker not in text, f"{file}: contains '{marker}'"
