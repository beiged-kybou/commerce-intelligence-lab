"""Describes a source: origin, licence, and how to read it."""

import hashlib
from pathlib import Path

import yaml
from pydantic import BaseModel

from intel_lab.core.config import get_settings
from intel_lab.core.errors import NotFoundError


class Manifest(BaseModel):
    """One file in ``configs/datasets``."""

    key: str
    title: str
    source_uri: str
    license: str
    citation: str
    download_url: str | None = None
    file_name: str
    expected_sha256: str | None = None
    adapter: str
    currency: str
    timezone: str

    @property
    def file_path(self) -> Path:
        """Where the untouched source file is kept."""
        return get_settings().data_root / self.file_name


def load_manifest(key: str) -> Manifest:
    """Read the manifest with this key."""
    known = {path.stem: path for path in get_settings().dataset_config_directory.glob("*.yaml")}
    if key not in known:
        raise NotFoundError("dataset_unknown", f"No dataset is configured with the key {key}.")
    return Manifest.model_validate(yaml.safe_load(known[key].read_text(encoding="utf-8")))


def file_sha256(path: Path) -> str:
    """Return the checksum that identifies a file's exact content."""
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()
