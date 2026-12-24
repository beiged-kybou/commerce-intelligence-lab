"""Fetches source files once and refuses files that are not what we expect."""

import shutil
import urllib.request

from intel_lab.core.errors import DomainError, NotFoundError
from intel_lab.ingestion.manifest import SourceFile, file_sha256

TIMEOUT_SECONDS = 60


def _download(source: SourceFile) -> None:
    """Save the source file, under its final name only once it is complete."""
    if source.download_url is None:
        raise NotFoundError("file_missing", f"Place the source file at {source.file_path}.")
    source.file_path.parent.mkdir(parents=True, exist_ok=True)
    partial = source.file_path.with_suffix(".partial")
    with (
        urllib.request.urlopen(source.download_url, timeout=TIMEOUT_SECONDS) as response,
        partial.open("wb") as file,
    ):
        shutil.copyfileobj(response, file)
    partial.replace(source.file_path)


def ensure_source_file(source: SourceFile) -> str:
    """Make sure the source file is present and return its checksum."""
    if not source.file_path.exists():
        _download(source)
    checksum = file_sha256(source.file_path)
    if source.expected_sha256 not in (None, checksum):
        raise DomainError("file_changed", f"{source.file_name} is not the expected file.")
    return checksum
