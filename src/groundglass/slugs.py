"""Slug generation helpers."""

import re
from collections.abc import Iterable

from slugify import slugify as python_slugify

RESERVED_SLUGS = {
    "about",
    "links",
    "contact",
    "img",
    "assets",
    "admin",
    "api",
    "static",
    "preview",
}


def slugify(title: str) -> str:
    """Convert a title to a valid, lower-case, 64-character slug."""
    result = python_slugify(str(title), separator="-", lowercase=True)
    result = re.sub(r"-+", "-", result).strip("-")
    if not result:
        return "untitled"
    if len(result) > 64:
        result = result[:64].rstrip("-")
    if not result:
        return "untitled"
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", result):
        return "untitled"
    return result


def unique_slug(title: str, existing: Iterable[str]) -> str:
    """Generate a unique slug, including a counter for reserved or taken names."""
    taken = set(existing)
    base = slugify(title)
    if base not in RESERVED_SLUGS and base not in taken:
        return base

    counter = 2
    while True:
        suffix = f"-{counter}"
        candidate = f"{base[: 64 - len(suffix)].rstrip('-')}{suffix}"
        if candidate not in taken:
            return candidate
        counter += 1
