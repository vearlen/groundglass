"""Shared helpers for tests that start from the example site and break one rule.

A "site" is the plain-dict form used by tests.contract_checker:
{"config": ..., "galleries": {slug: ...}, "gallery_dirs": {slug: dir}, "pages": {name: ...}}
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

PLACEHOLDER_JPEG = b"\xff\xd8\xff\xd9"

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


def _dump(data: Any, path: Path) -> None:
    yaml = YAML(typ="safe")
    yaml.default_flow_style = False
    yaml.allow_unicode = True
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        yaml.dump(data, handle)


def write_site(site: dict[str, Any], root: Path) -> Path:
    """Write a site dict as a project folder, with placeholder originals and assets."""
    root.mkdir(parents=True, exist_ok=True)
    _dump(site["config"], root / "groundglass.yaml")
    for slug, gallery in site["galleries"].items():
        directory = site["gallery_dirs"].get(slug, slug)
        _dump(gallery, root / "content" / "galleries" / directory / "gallery.yaml")
    for name, page in site["pages"].items():
        _dump(page, root / "content" / "pages" / f"{name}.yaml")

    originals = (root / site["config"].get("originals_dir", "./originals")).resolve()
    for gallery in site["galleries"].values():
        for photo in gallery.get("photos", []):
            target = (originals / str(photo.get("file", ""))).resolve()
            if originals in target.parents and target.suffix.lower() in {".jpg", ".jpeg"}:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(PLACEHOLDER_JPEG)
    assets = [site["config"].get("favicon"), site["config"].get("logo")]
    assets.append(site["pages"].get("about", {}).get("image"))
    for asset in assets:
        if asset and str(asset).startswith("assets/"):
            path = root / asset
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"placeholder")
    return root
