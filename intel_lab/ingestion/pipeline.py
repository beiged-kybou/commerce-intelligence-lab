"""Takes a dataset from its source file to the warehouse."""

from collections.abc import Callable
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from intel_lab.db.base import Base
from intel_lab.ingestion import commerceflow, olist, online_retail
from intel_lab.ingestion.download import ensure_source_file
from intel_lab.ingestion.manifest import Manifest, load_manifest
from intel_lab.ingestion.quality import QualityReport, assess
from intel_lab.models import Dataset, FactDelivery, FactLead
from intel_lab.warehouse.load import replace_dataset

# To support a new source, write a reader and add it here.
READERS: dict[str, Callable[[Path], pd.DataFrame]] = {
    "online_retail": online_retail.read,
    "commerceflow": commerceflow.read,
    "olist": olist.read,
}
# Readers of further facts, for sources that know more than order lines.
EXTRA_READERS: dict[str, dict[type[Base], Callable[[Manifest], pd.DataFrame]]] = {
    "olist": {FactDelivery: olist.read_deliveries, FactLead: olist.read_leads},
}


def add_local_dates(lines: pd.DataFrame, timezone: str) -> pd.DataFrame:
    """Attach the shop's timezone and the calendar day on its own clock."""
    moments = lines["ordered_at"]
    if moments.dt.tz is None:
        # Fails on a time that the change to summer or winter time makes unclear.
        moments = moments.dt.tz_localize(timezone)
    local = moments.dt.tz_convert(timezone)
    return lines.assign(ordered_at=local, order_date=local.dt.date)


def describe(
    manifest: Manifest, checksum: str, lines: pd.DataFrame, quality: QualityReport
) -> Dataset:
    """Create the register entry of an import."""
    accepted = lines.loc[lines["excluded_because"].isna(), "order_date"]
    return Dataset(
        **manifest.model_dump(
            include={"key", "title", "source_uri", "license", "currency", "timezone", "file_name"}
        ),
        file_sha256=checksum,
        first_order_date=accepted.min(),
        last_order_date=accepted.max(),
        quality=quality.model_dump(),
    )


def import_dataset(session: Session, key: str) -> QualityReport:
    """Read, check and load one configured dataset."""
    manifest = load_manifest(key)
    checksum = ensure_source_file(manifest)
    for file in manifest.extra_files:
        ensure_source_file(file)
    lines = add_local_dates(READERS[manifest.adapter](manifest.file_path), manifest.timezone)
    quality = assess(lines)
    extra = {
        model: read(manifest) for model, read in EXTRA_READERS.get(manifest.adapter, {}).items()
    }
    replace_dataset(session, describe(manifest, checksum, lines, quality), lines, extra)
    return quality
