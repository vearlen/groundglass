"""Independent checker for the rules in docs/contracts/rules.md.

Phase 0 only: it proves that the example site is valid and that the rules catch
mistakes. In Phase 1 the pydantic models replace it; delete this module then.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

FONTS = {"roboto", "inter", "source-sans-3", "lora", "eb-garamond"}
NETWORKS = {
    "instagram",
    "flickr",
    "facebook",
    "youtube",
    "vimeo",
    "behance",
    "linkedin",
    "mastodon",
    "x",
    "500px",
}
RESERVED_SLUGS = {"about", "links", "contact", "img", "assets", "admin", "api", "static", "preview"}
PAGES = {"about", "links", "contact"}
VIEWS = {"slideshow", "grid"}
TOP_KEYS = {
    "schema_version",
    "title",
    "tagline",
    "copyright",
    "favicon",
    "logo",
    "home_gallery",
    "menu",
    "theme",
    "slideshow",
    "footer",
    "publish",
    "originals_dir",
    "image",
    "deploy",
}
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
PHOTO_ID_RE = re.compile(r"^[0-9a-f]{12}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

Site = dict[str, Any]


def _load(path: Path) -> Any:
    return YAML(typ="safe").load(path.read_text(encoding="utf-8"))


def load_site(root: Path) -> Site:
    """Load a site project folder into plain dicts."""
    galleries: dict[str, Any] = {}
    gallery_dirs: dict[str, str] = {}
    for file in sorted((root / "content" / "galleries").glob("*/gallery.yaml")):
        data = _load(file)
        galleries[data["slug"]] = data
        gallery_dirs[data["slug"]] = file.parent.name
    pages = {file.stem: _load(file) for file in sorted((root / "content" / "pages").glob("*.yaml"))}
    return {
        "config": _load(root / "groundglass.yaml"),
        "galleries": galleries,
        "gallery_dirs": gallery_dirs,
        "pages": pages,
    }


def _is_http_url(value: Any) -> bool:
    return isinstance(value, str) and value.startswith(("http://", "https://"))


def check_site(site: Site) -> list[str]:
    """Return rule violations (ERROR level) as readable strings."""
    errors: list[str] = []
    cfg = site["config"]
    galleries = site["galleries"]

    for key in cfg:
        if key not in TOP_KEYS:
            errors.append(f"groundglass.yaml: unknown key '{key}'")
    if cfg.get("schema_version") != 1:
        errors.append("groundglass.yaml: schema_version must be 1")
    if not cfg.get("title"):
        errors.append("groundglass.yaml: title is required")

    home = cfg.get("home_gallery")
    if home not in galleries:
        errors.append(f"groundglass.yaml: home_gallery '{home}' does not exist")
    elif not galleries[home].get("published"):
        errors.append("groundglass.yaml: home_gallery must be published")

    seen_galleries: set[str] = set()
    seen_pages: set[str] = set()
    for i, item in enumerate(cfg.get("menu", [])):
        where = f"groundglass.yaml: menu[{i}]"
        kind = item.get("type")
        if kind == "gallery":
            slug = item.get("slug")
            if slug not in galleries:
                errors.append(f"{where}: gallery '{slug}' does not exist")
            if slug in seen_galleries:
                errors.append(f"{where}: gallery '{slug}' listed twice")
            seen_galleries.add(slug)
        elif kind == "page":
            page = item.get("page")
            if page not in PAGES:
                errors.append(f"{where}: unknown page '{page}'")
            elif page not in site["pages"]:
                errors.append(f"{where}: page file for '{page}' is missing")
            if page in seen_pages:
                errors.append(f"{where}: page '{page}' listed twice")
            seen_pages.add(page)
        elif kind == "link":
            if not item.get("label"):
                errors.append(f"{where}: link label is empty")
            if not _is_http_url(item.get("url")):
                errors.append(f"{where}: link url must be http or https")
        else:
            errors.append(f"{where}: unknown menu type '{kind}'")

    theme = cfg.get("theme", {})
    if theme.get("font") not in FONTS:
        errors.append(f"groundglass.yaml: theme.font '{theme.get('font')}' is not allowed")
    for name, value in theme.get("colors", {}).items():
        if not HEX_COLOR_RE.match(str(value)):
            errors.append(f"groundglass.yaml: theme.colors.{name} must be #rrggbb")

    seconds = cfg.get("slideshow", {}).get("autoplay_seconds")
    if not isinstance(seconds, int) or not 1 <= seconds <= 30:
        errors.append("groundglass.yaml: slideshow.autoplay_seconds must be 1-30")

    image = cfg.get("image", {})
    sizes = image.get("sizes", [])
    max_edge = image.get("max_edge")
    if sizes != sorted(sizes) or not all(isinstance(s, int) and 200 <= s <= 4000 for s in sizes):
        errors.append("groundglass.yaml: image.sizes must be ascending integers 200-4000")
    if not isinstance(max_edge, int) or not 800 <= max_edge <= 4000:
        errors.append("groundglass.yaml: image.max_edge must be 800-4000")
    elif sizes and sizes[-1] > max_edge:
        errors.append("groundglass.yaml: image.sizes must not exceed image.max_edge")
    quality = image.get("quality")
    if not isinstance(quality, int) or not 60 <= quality <= 95:
        errors.append("groundglass.yaml: image.quality must be 60-95")

    base_url = cfg.get("deploy", {}).get("base_url", "")
    if not (base_url.startswith("/") and base_url.endswith("/")):
        errors.append("groundglass.yaml: deploy.base_url must start and end with '/'")

    favicon = cfg.get("favicon")
    if favicon and not (
        str(favicon).startswith("assets/")
        and str(favicon).lower().endswith((".png", ".ico", ".svg"))
    ):
        errors.append("groundglass.yaml: favicon must be a png, ico, or svg under assets/")

    for slug, gallery in galleries.items():
        where = f"gallery '{slug}'"
        if not SLUG_RE.match(slug) or len(slug) > 64:
            errors.append(f"{where}: invalid slug")
        if slug in RESERVED_SLUGS:
            errors.append(f"{where}: slug is reserved")
        if site["gallery_dirs"].get(slug) != slug:
            errors.append(f"{where}: directory name must equal the slug")
        if not gallery.get("title"):
            errors.append(f"{where}: title is required")
        if gallery.get("view") not in VIEWS:
            errors.append(f"{where}: view must be slideshow or grid")
        ids: list[str] = []
        for j, photo in enumerate(gallery.get("photos", [])):
            at = f"{where}: photos[{j}]"
            if not PHOTO_ID_RE.match(str(photo.get("id"))):
                errors.append(f"{at}: id must be 12 lowercase hex characters")
            ids.append(photo.get("id"))
            file = str(photo.get("file", ""))
            if not file.lower().endswith((".jpg", ".jpeg")):
                errors.append(f"{at}: file must be a JPEG")
            if ".." in Path(file).parts or Path(file).is_absolute():
                errors.append(f"{at}: file must stay inside originals_dir")
            for dim in ("width", "height"):
                if not isinstance(photo.get(dim), int) or photo[dim] <= 0:
                    errors.append(f"{at}: {dim} must be a positive integer")
        if len(ids) != len(set(ids)):
            errors.append(f"{where}: duplicate photo id")
        cover = gallery.get("cover")
        if cover is not None and cover not in ids:
            errors.append(f"{where}: cover is not a photo of this gallery")

    links = site["pages"].get("links", {})
    for i, item in enumerate(links.get("items", [])):
        network = item.get("network")
        if network is not None and network not in NETWORKS:
            errors.append(f"links.yaml: items[{i}]: unknown network '{network}'")
        if not _is_http_url(item.get("url")):
            errors.append(f"links.yaml: items[{i}]: url must be http or https")
    contact = site["pages"].get("contact", {})
    if contact.get("email") and not EMAIL_RE.match(contact["email"]):
        errors.append("contact.yaml: email is not valid")
    return errors


def warn_site(site: Site) -> list[str]:
    """Return WARNING-level findings from rules.md."""
    warnings: list[str] = []
    menu_slugs = {
        i.get("slug") for i in site["config"].get("menu", []) if i.get("type") == "gallery"
    }
    home = site["config"].get("home_gallery")
    for slug, gallery in site["galleries"].items():
        if not gallery.get("published"):
            continue
        if not gallery.get("photos"):
            warnings.append(f"gallery '{slug}': published but empty")
        if slug != home and slug not in menu_slugs:
            warnings.append(f"gallery '{slug}': published but not in the menu")
        for j, photo in enumerate(gallery.get("photos", [])):
            if not photo.get("alt"):
                warnings.append(f"gallery '{slug}': photos[{j}]: empty alt text")
    return warnings
