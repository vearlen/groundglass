"""Phase 1: YAML storage. Atomic writes, round-trip, and the changed-on-disk guard."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from groundglass.storage import ConflictError, load_document


def _bump_mtime(path: Path) -> None:
    """Make the file look modified, even on file systems with coarse timestamps."""
    stat = path.stat()
    later = stat.st_mtime_ns + 5_000_000_000
    os.utime(path, ns=(later, later))


def test_round_trip_keeps_comments_order_and_formatting(example_site_dir: Path, tmp_path: Path):
    original = (example_site_dir / "groundglass.yaml").read_text(encoding="utf-8")
    target = tmp_path / "groundglass.yaml"
    target.write_text(original, encoding="utf-8", newline="\n")

    doc = load_document(target)
    doc.data["title"] = "Another Name"
    doc.save()

    expected = original.replace("title: Jane Doe Photography", "title: Another Name", 1)
    assert target.read_text(encoding="utf-8") == expected


def test_round_trip_without_changes_is_byte_identical(example_site_dir: Path, tmp_path: Path):
    source = example_site_dir / "content" / "galleries" / "street-2025" / "gallery.yaml"
    target = tmp_path / "gallery.yaml"
    target.write_bytes(source.read_bytes())
    before = target.read_bytes()

    doc = load_document(target)
    doc.save()

    assert target.read_bytes() == before


def test_accented_text_is_written_unescaped_with_lf_endings(tmp_path: Path):
    target = tmp_path / "x.yaml"
    target.write_text("title: Old\n", encoding="utf-8", newline="\n")

    doc = load_document(target)
    doc.data["title"] = "Café «Wiener» – Zürich"
    doc.save()

    raw = target.read_bytes()
    assert "Café «Wiener» – Zürich".encode() in raw
    assert b"\r\n" not in raw
    assert raw.endswith(b"\n")


def test_missing_file_raises_file_not_found(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_document(tmp_path / "nope.yaml")


def test_save_refuses_to_overwrite_a_file_changed_on_disk(tmp_path: Path):
    target = tmp_path / "x.yaml"
    target.write_text("title: Original\n", encoding="utf-8")
    doc = load_document(target)

    target.write_text("title: Changed elsewhere\n", encoding="utf-8")
    _bump_mtime(target)

    doc.data["title"] = "Mine"
    with pytest.raises(ConflictError):
        doc.save()
    assert target.read_text(encoding="utf-8") == "title: Changed elsewhere\n"


def test_reload_picks_up_external_changes_and_allows_saving(tmp_path: Path):
    target = tmp_path / "x.yaml"
    target.write_text("title: Original\ntagline: One\n", encoding="utf-8")
    doc = load_document(target)

    target.write_text("title: Changed elsewhere\ntagline: One\n", encoding="utf-8")
    _bump_mtime(target)

    doc.reload()
    assert doc.data["title"] == "Changed elsewhere"
    doc.data["tagline"] = "Two"
    doc.save()
    assert target.read_text(encoding="utf-8") == "title: Changed elsewhere\ntagline: Two\n"


def test_consecutive_saves_do_not_conflict_with_themselves(tmp_path: Path):
    target = tmp_path / "x.yaml"
    target.write_text("count: 0\n", encoding="utf-8")
    doc = load_document(target)
    for value in (1, 2, 3):
        doc.data["count"] = value
        doc.save()
    assert target.read_text(encoding="utf-8") == "count: 3\n"


def test_failed_write_leaves_the_original_intact_and_no_temp_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    target = tmp_path / "x.yaml"
    target.write_text("title: Original\n", encoding="utf-8")
    doc = load_document(target)
    doc.data["title"] = "New"

    def boom(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError, match="disk full"):
        doc.save()
    monkeypatch.undo()

    assert target.read_text(encoding="utf-8") == "title: Original\n"
    assert [p.name for p in tmp_path.iterdir()] == ["x.yaml"]


def test_successful_save_leaves_no_temp_files(tmp_path: Path):
    target = tmp_path / "x.yaml"
    target.write_text("title: Original\n", encoding="utf-8")
    doc = load_document(target)
    doc.data["title"] = "New"
    doc.save()
    assert [p.name for p in tmp_path.iterdir()] == ["x.yaml"]
