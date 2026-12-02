"""Phase 1: slug generation (docs/contracts/rules.md, "slug generation")."""

from __future__ import annotations

import re

import pytest

from groundglass.slugs import slugify, unique_slug

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Estonian bus stops", "estonian-bus-stops"),
        ("  Hello,   World!!  ", "hello-world"),
        ("Ünïcödé Café", "unicode-cafe"),
        ("Zürich Café", "zurich-cafe"),
        ("Wiener Würstel Straße", "wiener-wurstel-strasse"),
        ("Father's life", "father-s-life"),
        ('Festival "Empty Hills"', "festival-empty-hills"),
    ],
)
def test_slugify_examples(title: str, expected: str) -> None:
    assert slugify(title) == expected


@pytest.mark.parametrize("title", ["Épistola non erubescit", "a" * 200, "***", "   ", "<b>x</b>"])
def test_slugify_always_returns_a_valid_slug(title: str) -> None:
    slug = slugify(title)
    assert SLUG_RE.match(slug)
    assert len(slug) <= 64


def test_slugify_falls_back_to_untitled() -> None:
    assert slugify("***") == "untitled"
    assert slugify("") == "untitled"


def test_slugify_truncates_at_a_word_boundary() -> None:
    slug = slugify("word " * 40)
    assert len(slug) <= 64
    assert not slug.endswith("-")


def test_unique_slug_adds_a_counter_on_collision() -> None:
    assert unique_slug("Harbour", set()) == "harbour"
    assert unique_slug("Harbour", {"harbour"}) == "harbour-2"
    assert unique_slug("Harbour", {"harbour", "harbour-2"}) == "harbour-3"


@pytest.mark.parametrize("reserved", ["About", "Links", "Contact", "img", "Assets", "admin"])
def test_unique_slug_never_returns_a_reserved_word(reserved: str) -> None:
    slug = unique_slug(reserved, set())
    assert slug == f"{reserved.lower()}-2"


def test_unique_slug_keeps_the_length_limit_with_a_counter() -> None:
    long_title = "a" * 64
    taken = {slugify(long_title)}
    slug = unique_slug(long_title, taken)
    assert slug not in taken
    assert len(slug) <= 64
    assert SLUG_RE.match(slug)
