"""Shared test fixtures."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest

from tests.contract_checker import load_site
from tests.mutations import write_site

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "docs" / "contracts"
EXAMPLE_SITE = CONTRACTS / "examples" / "site"


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def example_site_dir() -> Path:
    return EXAMPLE_SITE


@pytest.fixture
def site_dict(example_site_dir: Path) -> dict[str, Any]:
    """The example site as plain dicts, safe to mutate."""
    return copy.deepcopy(load_site(example_site_dir))


@pytest.fixture
def site_copy(tmp_path: Path, site_dict: dict[str, Any]) -> Path:
    """The example site written to a temp folder, with placeholder originals and assets."""
    return write_site(site_dict, tmp_path / "site")
