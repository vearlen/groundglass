"""YAML storage and atomic project writes."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML


class ConflictError(Exception):
    """Raised when a file changed after it was loaded."""


class Document:
    def __init__(self, path: Path, data: Any, mtime_ns: int) -> None:
        self.path = Path(path)
        self.data = data
        self.mtime_ns = mtime_ns

    def reload(self) -> None:
        yaml = _yaml()
        with self.path.open("r", encoding="utf-8", newline="\n") as handle:
            self.data = yaml.load(handle)
        self.mtime_ns = self.path.stat().st_mtime_ns

    def save(self) -> None:
        if self.path.stat().st_mtime_ns != self.mtime_ns:
            raise ConflictError(
                f"{self.path} changed on disk after it was loaded; reload before saving"
            )

        yaml = _yaml()
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{self.path.name}.", suffix=".tmp", dir=self.path.parent
        )
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                yaml.dump(self.data, handle)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, self.path)
            self.mtime_ns = self.path.stat().st_mtime_ns
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise


def _yaml() -> YAML:
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.allow_unicode = True
    yaml.indent(mapping=2, sequence=4, offset=2)
    yaml.default_flow_style = False
    yaml.representer.add_representer(
        type(None),
        lambda representer, _data: representer.represent_scalar(
            "tag:yaml.org,2002:null",
            "null",
        ),
    )
    return yaml


def load_document(path: str | os.PathLike[str]) -> Document:
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(target)
    yaml = _yaml()
    with target.open("r", encoding="utf-8", newline="\n") as handle:
        data = yaml.load(handle)
    return Document(target, data, target.stat().st_mtime_ns)
