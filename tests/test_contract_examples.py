"""Phase 0: the contract documents and the example site are valid and the rules bite."""

from __future__ import annotations

import copy
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.contract_checker import check_site, load_site, warn_site

CONTRACT_FILES = ["README.md", "layout.md", "cli.md", "rules.md"]

Mutation = Callable[[dict[str, Any]], None]


def _rename_first_gallery_slug(site: dict[str, Any]) -> None:
    site["galleries"]["street-2025"]["slug"] = "about"
    site["galleries"]["about"] = site["galleries"].pop("street-2025")
    site["gallery_dirs"]["about"] = site["gallery_dirs"].pop("street-2025")


MUTATIONS: list[tuple[str, Mutation, str]] = [
    ("unknown top-level key", lambda s: s["config"].update(colour="red"), "unknown key"),
    ("wrong schema version", lambda s: s["config"].update(schema_version=2), "schema_version"),
    ("missing home gallery", lambda s: s["config"].update(home_gallery="nope"), "home_gallery"),
    (
        "menu references unknown gallery",
        lambda s: s["config"]["menu"].append({"type": "gallery", "slug": "ghost"}),
        "does not exist",
    ),
    (
        "gallery listed twice in menu",
        lambda s: s["config"]["menu"].append({"type": "gallery", "slug": "street-2025"}),
        "listed twice",
    ),
    (
        "javascript link in menu",
        lambda s: s["config"]["menu"].append(
            {"type": "link", "label": "x", "url": "javascript:alert(1)"}
        ),
        "http or https",
    ),
    ("font not in list", lambda s: s["config"]["theme"].update(font="comic-sans"), "not allowed"),
    (
        "bad color",
        lambda s: s["config"]["theme"]["colors"].update(background="grey"),
        "#rrggbb",
    ),
    (
        "sizes not ascending",
        lambda s: s["config"]["image"].update(sizes=[800, 400]),
        "ascending",
    ),
    (
        "sizes above max edge",
        lambda s: s["config"]["image"].update(sizes=[400, 3000], max_edge=2500),
        "max_edge",
    ),
    (
        "base url without trailing slash",
        lambda s: s["config"]["deploy"].update(base_url="/portfolio"),
        "base_url",
    ),
    ("reserved slug", _rename_first_gallery_slug, "reserved"),
    (
        "path traversal in photo file",
        lambda s: s["galleries"]["harbour"]["photos"][0].update(file="../secret.jpg"),
        "inside originals_dir",
    ),
    (
        "non-jpeg photo",
        lambda s: s["galleries"]["harbour"]["photos"][0].update(file="harbour/a.png"),
        "JPEG",
    ),
    (
        "cover not in gallery",
        lambda s: s["galleries"]["harbour"].update(cover="000000000000"),
        "cover",
    ),
    (
        "duplicate photo id",
        lambda s: s["galleries"]["harbour"]["photos"][1].update(
            id=s["galleries"]["harbour"]["photos"][0]["id"]
        ),
        "duplicate photo id",
    ),
    (
        "unknown social network",
        lambda s: s["pages"]["links"]["items"][0].update(network="myspace"),
        "unknown network",
    ),
    (
        "invalid contact email",
        lambda s: s["pages"]["contact"].update(email="not-an-email"),
        "email",
    ),
]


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
