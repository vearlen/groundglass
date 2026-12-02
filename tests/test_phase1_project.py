"""Phase 1: loading and checking a site project (models, cross-references, files)."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest

from groundglass.config import (
    ProjectError,
    ProjectNotFoundError,
    check_project,
    find_project_root,
    load_project,
)
from tests.mutations import MUTATIONS, Mutation, write_site


def _errors(root: Path) -> list:
    return [i for i in check_project(root) if i.level == "error"]


def _warnings(root: Path) -> list:
    return [i for i in check_project(root) if i.level == "warning"]


def test_valid_site_has_only_the_documented_warning(site_copy: Path) -> None:
    assert _errors(site_copy) == []
    warnings = _warnings(site_copy)
    assert len(warnings) == 1
    assert "alt" in warnings[0].message
    assert warnings[0].file == "content/galleries/harbour/gallery.yaml"
    assert warnings[0].field == "photos[1].alt"


def test_load_project_exposes_validated_models(site_copy: Path) -> None:
    project = load_project(site_copy)

    assert project.root == site_copy
    assert project.config.title == "Jane Doe Photography"
    assert project.config.home_gallery == "harbour"
    assert project.config.image.sizes == [400, 800, 1600, 2500]
    assert project.config.theme.font == "roboto"
    assert [item.type for item in project.config.menu] == [
        "gallery",
        "page",
        "page",
        "page",
        "link",
    ]

    assert set(project.galleries) == {"harbour", "street-2025"}
    harbour = project.galleries["harbour"]
    assert harbour.view == "slideshow"
    assert harbour.cover == "3f9a1c7e5b20"
    assert harbour.photos[0].id == "3f9a1c7e5b20"
    assert harbour.photos[0].width == 4000
    assert project.galleries["street-2025"].description.startswith("Photographs made")

    assert set(project.pages) == {"about", "links", "contact"}
    assert project.pages["contact"].email == "jane@example.org"
    assert project.pages["links"].items[0].network == "instagram"


@pytest.mark.parametrize(("name", "mutate", "expected"), MUTATIONS, ids=[m[0] for m in MUTATIONS])
def test_every_contract_rule_is_enforced(
    tmp_path: Path, site_dict: dict[str, Any], name: str, mutate: Mutation, expected: str
) -> None:
    mutate(site_dict)
    root = write_site(site_dict, tmp_path / "broken")

    errors = _errors(root)

    assert any(expected in e.message for e in errors), f"{name}: expected '{expected}' in {errors}"
    assert all(e.file for e in errors), f"{name}: every error must name a file: {errors}"


def test_load_project_raises_with_all_issues_on_errors(
    tmp_path: Path, site_dict: dict[str, Any]
) -> None:
    site_dict["config"]["theme"]["font"] = "comic-sans"
    site_dict["galleries"]["harbour"]["view"] = "carousel"
    root = write_site(site_dict, tmp_path / "broken")

    with pytest.raises(ProjectError) as caught:
        load_project(root)

    assert len(caught.value.issues) >= 2
    assert "groundglass.yaml" in str(caught.value)


def test_unknown_key_in_nested_data_names_file_and_field(
    tmp_path: Path, site_dict: dict[str, Any]
) -> None:
    site_dict["galleries"]["harbour"]["photos"][0]["colour_label"] = "red"
    root = write_site(site_dict, tmp_path / "broken")

    errors = _errors(root)

    match = [e for e in errors if "unknown key" in e.message]
    assert match
    assert match[0].file == "content/galleries/harbour/gallery.yaml"
    assert match[0].field == "photos[0].colour_label"


def test_issue_string_format_is_file_field_message(site_copy: Path) -> None:
    (site_copy / "originals" / "harbour" / "IMG_0001.jpg").unlink()

    errors = _errors(site_copy)

    assert len(errors) == 1
    text = str(errors[0])
    assert text.startswith("content/galleries/harbour/gallery.yaml: photos[0].file: ")
    assert "not found" in text


def test_missing_original_is_ignored_for_unpublished_galleries(
    tmp_path: Path, site_dict: dict[str, Any]
) -> None:
    site_dict["galleries"]["street-2025"]["published"] = False
    root = write_site(site_dict, tmp_path / "draft")
    for file in (root / "originals" / "street-2025").iterdir():
        file.unlink()

    assert _errors(root) == []


def test_menu_page_without_its_file_is_an_error(site_copy: Path) -> None:
    (site_copy / "content" / "pages" / "contact.yaml").unlink()

    errors = _errors(site_copy)

    assert any(
        e.file == "groundglass.yaml" and e.field.startswith("menu[") and "missing" in e.message
        for e in errors
    ), errors


def test_unpublished_home_gallery_is_an_error(tmp_path: Path, site_dict: dict[str, Any]) -> None:
    site_dict["galleries"]["harbour"]["published"] = False
    root = write_site(site_dict, tmp_path / "broken")

    errors = _errors(root)

    assert any("home_gallery" in e.message and "published" in e.message for e in errors)


def test_published_gallery_missing_from_menu_is_only_a_warning(
    tmp_path: Path, site_dict: dict[str, Any]
) -> None:
    other = copy.deepcopy(site_dict["galleries"]["street-2025"])
    other["slug"] = "unlisted"
    other["folder"] = "unlisted"
    for photo in other["photos"]:
        photo["file"] = photo["file"].replace("street-2025", "unlisted")
    site_dict["galleries"]["unlisted"] = other
    site_dict["gallery_dirs"]["unlisted"] = "unlisted"
    root = write_site(site_dict, tmp_path / "unlisted")

    assert _errors(root) == []
    assert any("menu" in w.message for w in _warnings(root))


def test_empty_published_gallery_is_only_a_warning(
    tmp_path: Path, site_dict: dict[str, Any]
) -> None:
    site_dict["galleries"]["harbour"]["photos"] = []
    site_dict["galleries"]["harbour"]["cover"] = None
    root = write_site(site_dict, tmp_path / "empty")

    assert _errors(root) == []
    assert any("empty" in w.message for w in _warnings(root))


def test_invalid_yaml_syntax_is_reported_with_file_and_line(site_copy: Path) -> None:
    (site_copy / "groundglass.yaml").write_text("title: [unclosed\nhome_gallery: x\n")

    errors = _errors(site_copy)

    assert errors
    assert errors[0].file == "groundglass.yaml"
    assert "line" in errors[0].message.lower()


def test_missing_config_file_is_an_error(site_copy: Path) -> None:
    (site_copy / "groundglass.yaml").unlink()

    errors = _errors(site_copy)

    assert errors
    assert errors[0].file == "groundglass.yaml"


def test_find_project_root_searches_parent_directories(site_copy: Path) -> None:
    nested = site_copy / "content" / "galleries" / "harbour"
    assert find_project_root(nested) == site_copy
    assert find_project_root(site_copy) == site_copy


def test_find_project_root_raises_outside_a_project(tmp_path: Path) -> None:
    with pytest.raises(ProjectNotFoundError):
        find_project_root(tmp_path)
