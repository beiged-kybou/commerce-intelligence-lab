"""The register of imported datasets."""

from datetime import date, datetime
from typing import Any

from sqlalchemy.orm import Mapped, mapped_column

from intel_lab.db.base import Base, utc_now


class Dataset(Base):
    """One imported source: where it came from, its licence and its quality."""

    __tablename__ = "datasets"

    key: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    source_uri: Mapped[str]
    license: Mapped[str]
    currency: Mapped[str]
    timezone: Mapped[str]
    file_name: Mapped[str]
    file_sha256: Mapped[str]
    first_order_date: Mapped[date]
    last_order_date: Mapped[date]
    quality: Mapped[dict[str, Any]]
    imported_at: Mapped[datetime] = mapped_column(default=utc_now)
