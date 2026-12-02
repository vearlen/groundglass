"""Project configuration loading and discovery."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from groundglass.models import (
    AboutPage,
    Config,
    ContactPage,
    Gallery,
    LinksPage,
)

RESERVED_SLUGS = {"about", "links", "contact", "img", "assets", "admin", "api", "static", "preview"}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HEX_RE = re.compile(r"^[0-9a-f]{12}$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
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
PAGES = {"about", "links", "contact"}


@dataclass(frozen=True)
class Issue:
    level: str
    file: str
    field: str
    message: str

    def __str__(self) -> str:
        if self.field:
            return f"{self.file}: {self.field}: {self.message}"
        return f"{self.file}: {self.message}"


class ProjectError(Exception):
    def __init__(self, issues: list[Issue]) -> None:
        self.issues = issues
        super().__init__("\n".join(str(issue) for issue in issues))


class ProjectNotFoundError(Exception):
    pass


@dataclass
class Project:
    root: Path
    config: Config
    galleries: dict[str, Gallery] = field(default_factory=dict)
    pages: dict[str, AboutPage | LinksPage | ContactPage] = field(default_factory=dict)


def find_project_root(start: str | Path) -> Path:
    current = Path(start).resolve()
    if not current.exists():
        raise ProjectNotFoundError(f"not a project directory: {current}")
    if current.is_file():
        current = current.parent
    while True:
        if (current / "groundglass.yaml").is_file():
            return current
        if current.parent == current:
            raise ProjectNotFoundError(f"no groundglass.yaml found from {start}")
        current = current.parent


def _safe_load(path: Path) -> tuple[Any | None, Issue | None]:
    if not path.is_file():
        return None, Issue("error", path.name, "", "file not found")
    yaml = YAML(typ="safe")
    try:
        with path.open("r", encoding="utf-8", newline="\n") as handle:
            return yaml.load(handle), None
    except YAMLError as exc:
        problem = getattr(exc, "problem", None) or str(exc).splitlines()[0]
        mark = getattr(exc, "problem_mark", None)
        line = mark.line + 1 if mark is not None else None
        suffix = f" at line {line}" if line is not None else ""
        rel = path.name
        return None, Issue("error", rel, "", f"invalid YAML: {problem}{suffix}")


def _relative(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _validation_issues(exc: ValidationError, root: Path, path: Path) -> list[Issue]:
    issues: list[Issue] = []
    rel = _relative(root, path)
    for error in exc.errors():
        loc = error["loc"]
        parts: list[str | int] = []
        for item in loc:
            if isinstance(item, int):
                parts.append(item)
            elif isinstance(item, str) and not (
                item in {"GalleryMenuItem", "PageMenuItem", "LinkMenuItem"} or item[0].isupper()
            ):
                parts.append(item)
        field_name = ""
        for part in parts:
            if isinstance(part, int):
                field_name += f"[{part}]"
            else:
                if field_name:
                    field_name += "."
                field_name += str(part)

        if error["type"] == "extra_forbidden":
            message = "unknown key"
        else:
            message = str(error["msg"]).removeprefix("Value error, ")
        issues.append(Issue("error", rel, field_name, message))
    return issues


def _format_location(loc: tuple[Any, ...]) -> str:
    output = ""
    for part in loc:
        if isinstance(part, int):
            output += f"[{part}]"
        elif isinstance(part, str) and not (
            part in {"GalleryMenuItem", "PageMenuItem", "LinkMenuItem"} or part[0].isupper()
        ):
            output += ("." if output and not output.endswith("]") else "") + part
    return output


def check_project(root: str | Path) -> list[Issue]:
    root = Path(root).resolve()
    issues: list[Issue] = []
    config_path = root / "groundglass.yaml"
    data, syntax_issue = _safe_load(config_path)
    if syntax_issue:
        issues.append(Issue("error", "groundglass.yaml", "", syntax_issue.message))
        return issues
    if data is None:
        issues.append(Issue("error", "groundglass.yaml", "", "file not found"))
        return issues

    config: Config | None = None
    try:
        config = Config.model_validate(data)
    except ValidationError as exc:
        issues.extend(_validation_issues(exc, root, config_path))

    galleries: dict[str, Gallery] = {}
    gallery_valid: set[str] = set()
    gallery_files: dict[str, Path] = {}
    galleries_root = root / "content" / "galleries"
    if galleries_root.is_dir():
        for file in sorted(galleries_root.glob("*/gallery.yaml")):
            rel = _relative(root, file)
            raw, syntax = _safe_load(file)
            if syntax:
                issues.append(Issue("error", rel, "", syntax.message))
                continue
            try:
                gallery = Gallery.model_validate(raw)
            except ValidationError as exc:
                issues.extend(_validation_issues(exc, root, file))
                continue
            galleries[gallery.slug] = gallery
            gallery_valid.add(gallery.slug)
            gallery_files[gallery.slug] = file

    pages: dict[str, AboutPage | LinksPage | ContactPage] = {}
    pages_root = root / "content" / "pages"
    if pages_root.is_dir():
        for name, model in (("about", AboutPage), ("links", LinksPage), ("contact", ContactPage)):
            file = pages_root / f"{name}.yaml"
            if not file.is_file():
                continue
            raw, syntax = _safe_load(file)
            if syntax:
                issues.append(Issue("error", _relative(root, file), "", syntax.message))
                continue
            try:
                pages[name] = model.model_validate(raw)
            except ValidationError as exc:
                issues.extend(_validation_issues(exc, root, file))

    if config is not None:
        if config.schema_version != 1:
            issues.append(
                Issue("error", "groundglass.yaml", "schema_version", "schema_version must equal 1")
            )
        if not config.title:
            issues.append(Issue("error", "groundglass.yaml", "title", "title is required"))
        if config.theme.font not in FONTS:
            issues.append(
                Issue(
                    "error",
                    "groundglass.yaml",
                    "theme.font",
                    f"font '{config.theme.font}' is not allowed",
                )
            )
        for name, value in vars(config.theme.colors).items():
            if not COLOR_RE.match(str(value)):
                issues.append(
                    Issue("error", "groundglass.yaml", f"theme.colors.{name}", "must be #rrggbb")
                )
        if not 1 <= config.slideshow.autoplay_seconds <= 30:
            issues.append(
                Issue(
                    "error",
                    "groundglass.yaml",
                    "slideshow.autoplay_seconds",
                    "must be 1-30",
                )
            )
        sizes = config.image.sizes
        if sizes != sorted(sizes) or not all(
            isinstance(size, int) and 200 <= size <= 4000 for size in sizes
        ):
            issues.append(
                Issue(
                    "error",
                    "groundglass.yaml",
                    "image.sizes",
                    "must be ascending integers 200-4000",
                )
            )
        if not 800 <= config.image.max_edge <= 4000:
            issues.append(Issue("error", "groundglass.yaml", "image.max_edge", "must be 800-4000"))
        elif sizes and sizes[-1] > config.image.max_edge:
            issues.append(
                Issue("error", "groundglass.yaml", "image.sizes", "must not exceed image.max_edge")
            )
        if not 60 <= config.image.quality <= 95:
            issues.append(Issue("error", "groundglass.yaml", "image.quality", "must be 60-95"))
        if not (config.deploy.base_url.startswith("/") and config.deploy.base_url.endswith("/")):
            issues.append(
                Issue(
                    "error",
                    "groundglass.yaml",
                    "deploy.base_url",
                    "deploy.base_url must start and end with '/'",
                )
            )
        for field_name, value in (("favicon", config.favicon), ("logo", config.logo)):
            if value:
                suffixes = (
                    (".png", ".ico", ".svg")
                    if field_name == "favicon"
                    else (".png", ".svg", ".jpg", ".jpeg")
                )
                if not str(value).startswith("assets/") or not str(value).lower().endswith(
                    suffixes
                ):
                    issues.append(
                        Issue(
                            "error",
                            "groundglass.yaml",
                            field_name,
                            f"{field_name} must be under assets/ with an allowed type",
                        )
                    )

        home = config.home_gallery
        if home not in galleries:
            issues.append(
                Issue(
                    "error",
                    "groundglass.yaml",
                    "home_gallery",
                    f"home_gallery '{home}' does not exist",
                )
            )
        elif home not in gallery_valid or not galleries[home].published:
            issues.append(
                Issue(
                    "error",
                    "groundglass.yaml",
                    "home_gallery",
                    "home_gallery must be published",
                )
            )

        seen_galleries: set[str] = set()
        seen_pages: set[str] = set()
        for index, item in enumerate(config.menu):
            field_name = f"menu[{index}]"
            kind = getattr(item, "type", None)
            if kind == "gallery":
                slug = item.slug
                if slug not in galleries:
                    issues.append(
                        Issue(
                            "error",
                            "groundglass.yaml",
                            f"{field_name}.slug",
                            f"gallery '{slug}' does not exist",
                        )
                    )
                if slug in seen_galleries:
                    issues.append(
                        Issue(
                            "error",
                            "groundglass.yaml",
                            f"{field_name}.slug",
                            f"gallery '{slug}' listed twice",
                        )
                    )
                seen_galleries.add(slug)
            elif kind == "page":
                page = item.page
                if page not in PAGES:
                    issues.append(
                        Issue(
                            "error",
                            "groundglass.yaml",
                            f"{field_name}.page",
                            f"unknown page '{page}'",
                        )
                    )
                elif page not in pages:
                    issues.append(
                        Issue(
                            "error",
                            "groundglass.yaml",
                            f"{field_name}.page",
                            f"page file for '{page}' is missing",
                        )
                    )
                if page in seen_pages:
                    issues.append(
                        Issue(
                            "error",
                            "groundglass.yaml",
                            f"{field_name}.page",
                            f"page '{page}' listed twice",
                        )
                    )
                seen_pages.add(page)
            elif kind == "link":
                if not item.label:
                    issues.append(
                        Issue(
                            "error",
                            "groundglass.yaml",
                            f"{field_name}.label",
                            "link label is empty",
                        )
                    )
                if not item.url.startswith(("http://", "https://")):
                    issues.append(
                        Issue(
                            "error",
                            "groundglass.yaml",
                            f"{field_name}.url",
                            "must be http or https",
                        )
                    )

    for slug, gallery in galleries.items():
        rel = _relative(root, gallery_files[slug])
        if not SLUG_RE.match(slug) or len(slug) > 64:
            issues.append(Issue("error", rel, "slug", "invalid slug"))
        if slug in RESERVED_SLUGS:
            issues.append(Issue("error", rel, "slug", "slug is reserved"))
        if gallery.folder != slug:
            issues.append(Issue("error", rel, "folder", "directory name must equal the slug"))
        directory = gallery_files[slug].parent.name
        if directory != slug:
            issues.append(Issue("error", rel, "slug", "directory name must equal the slug"))
        if not gallery.title:
            issues.append(Issue("error", rel, "title", "title is required"))
        if gallery.view not in {"slideshow", "grid"}:
            issues.append(Issue("error", rel, "view", "must be slideshow or grid"))

        ids: list[str] = []
        originals = (root / (config.originals_dir if config else "./originals")).resolve()
        for index, photo in enumerate(gallery.photos):
            photo_field = f"photos[{index}]"
            if not HEX_RE.match(photo.id):
                issues.append(
                    Issue(
                        "error", rel, f"{photo_field}.id", "id must be 12 lowercase hex characters"
                    )
                )
            if photo.id in ids:
                issues.append(Issue("error", rel, f"{photo_field}.id", "duplicate photo id"))
            ids.append(photo.id)
            if not isinstance(photo.width, int) or photo.width <= 0:
                issues.append(
                    Issue("error", rel, f"{photo_field}.width", "must be a positive integer")
                )
            if not isinstance(photo.height, int) or photo.height <= 0:
                issues.append(
                    Issue("error", rel, f"{photo_field}.height", "must be a positive integer")
                )
            file_name = photo.file
            path = Path(file_name)
            if path.is_absolute() or ".." in path.parts:
                issues.append(
                    Issue("error", rel, f"{photo_field}.file", "must stay inside originals_dir")
                )
            elif not file_name.lower().endswith((".jpg", ".jpeg")):
                issues.append(Issue("error", rel, f"{photo_field}.file", "file must be a JPEG"))
            else:
                original = (originals / path).resolve()
                if originals not in original.parents and original != originals:
                    issues.append(
                        Issue("error", rel, f"{photo_field}.file", "must stay inside originals_dir")
                    )
                elif gallery.published:
                    if not original.is_file():
                        issues.append(Issue("error", rel, f"{photo_field}.file", "file not found"))
                    else:
                        try:
                            signature = original.read_bytes()[:2]
                        except OSError:
                            signature = b""
                        if signature != b"\xff\xd8":
                            issues.append(
                                Issue("error", rel, f"{photo_field}.file", "file must be a JPEG")
                            )
        if gallery.cover is not None and gallery.cover not in ids:
            issues.append(Issue("error", rel, "cover", "cover is not a photo of this gallery"))

    links = pages.get("links")
    if isinstance(links, LinksPage):
        for index, item in enumerate(links.items):
            if item.network is not None and item.network not in NETWORKS:
                issues.append(
                    Issue(
                        "error",
                        "content/pages/links.yaml",
                        f"items[{index}].network",
                        f"unknown network '{item.network}'",
                    )
                )
            if not item.url.startswith(("http://", "https://")):
                issues.append(
                    Issue(
                        "error",
                        "content/pages/links.yaml",
                        f"items[{index}].url",
                        "must be http or https",
                    )
                )
    contact = pages.get("contact")
    if isinstance(contact, ContactPage) and contact.email and not EMAIL_RE.match(contact.email):
        issues.append(Issue("error", "content/pages/contact.yaml", "email", "email is not valid"))

    if config is not None:
        menu_slugs = {item.slug for item in config.menu if getattr(item, "type", None) == "gallery"}
        for slug, gallery in galleries.items():
            rel = _relative(root, gallery_files[slug])
            if not gallery.published:
                continue
            if not gallery.photos:
                issues.append(Issue("warning", rel, "", "published gallery is empty"))
            if slug != config.home_gallery and slug not in menu_slugs:
                issues.append(Issue("warning", rel, "", "published gallery is not in the menu"))
            for index, photo in enumerate(gallery.photos):
                if not photo.alt:
                    issues.append(
                        Issue(
                            "warning",
                            rel,
                            f"photos[{index}].alt",
                            "alt text is empty",
                        )
                    )

    return issues


def load_project(root: str | Path) -> Project:
    root = Path(root).resolve()
    issues = check_project(root)
    errors = [issue for issue in issues if issue.level == "error"]
    if errors:
        raise ProjectError(errors)

    data = YAML(typ="safe").load((root / "groundglass.yaml").read_text(encoding="utf-8"))
    config = Config.model_validate(data)
    galleries: dict[str, Gallery] = {}
    for file in sorted((root / "content" / "galleries").glob("*/gallery.yaml")):
        raw = YAML(typ="safe").load(file.read_text(encoding="utf-8"))
        gallery = Gallery.model_validate(raw)
        galleries[gallery.slug] = gallery
    pages: dict[str, AboutPage | LinksPage | ContactPage] = {}
    page_models = {"about": AboutPage, "links": LinksPage, "contact": ContactPage}
    for name, model in page_models.items():
        file = root / "content" / "pages" / f"{name}.yaml"
        if file.is_file():
            raw = YAML(typ="safe").load(file.read_text(encoding="utf-8"))
            pages[name] = model.model_validate(raw)
    return Project(root, config, galleries, pages)
