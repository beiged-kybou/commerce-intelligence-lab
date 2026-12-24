"""Fetches source files once and refuses files that are not what we expect."""

import shutil
import urllib.request

from intel_lab.core.errors import DomainError, NotFoundError
from intel_lab.ingestion.manifest import Manifest, file_sha256

TIMEOUT_SECONDS = 60


def _download(manifest: Manifest) -> None:
    """Save the source file, under its final name only once it is complete."""
    if manifest.download_url is None:
        raise NotFoundError("file_missing", f"Place the source file at {manifest.file_path}.")
    manifest.file_path.parent.mkdir(parents=True, exist_ok=True)
    partial = manifest.file_path.with_suffix(".partial")
    with (
        urllib.request.urlopen(manifest.download_url, timeout=TIMEOUT_SECONDS) as response,
        partial.open("wb") as file,
    ):
        shutil.copyfileobj(response, file)
    partial.replace(manifest.file_path)


def ensure_source_file(manifest: Manifest) -> str:
    """Make sure the source file is present and return its checksum."""
    if not manifest.file_path.exists():
        _download(manifest)
    checksum = file_sha256(manifest.file_path)
    if manifest.expected_sha256 not in (None, checksum):
        raise DomainError("file_changed", f"{manifest.file_name} is not the expected file.")
    return checksum
