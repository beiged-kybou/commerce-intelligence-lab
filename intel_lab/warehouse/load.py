"""Replaces the warehouse rows of one dataset in a single transaction."""

from pathlib import Path
from typing import cast

import pandas as pd
import psycopg
from psycopg.sql import SQL, Identifier
from sqlalchemy import delete, text
from sqlalchemy.orm import Session

from intel_lab.models import Dataset, DimCustomer, DimProduct, FactOrderLine, StagingOrderLine

BUILD_SQL = Path(__file__).with_name("sql") / "build.sql"
STAGING_COLUMNS = [column.name for column in StagingOrderLine.__table__.columns]
CHUNK_LINES = 100_000


def _copy(session: Session, lines: pd.DataFrame) -> None:
    """Stream lines into staging as CSV, far faster than single inserts."""
    connection = cast(psycopg.Connection, session.connection().connection.driver_connection)
    statement = SQL("COPY {} ({}) FROM STDIN (FORMAT csv)").format(
        Identifier(StagingOrderLine.__tablename__), SQL(", ").join(map(Identifier, STAGING_COLUMNS))
    )
    # Plain UTC times are many times faster to write than times with an offset.
    connection.execute("SET LOCAL TIME ZONE 'UTC'")
    lines = lines.assign(ordered_at=lines["ordered_at"].dt.tz_convert("UTC").dt.tz_localize(None))
    with connection.cursor() as cursor, cursor.copy(statement) as copy:
        for start in range(0, len(lines), CHUNK_LINES):
            chunk = lines.iloc[start : start + CHUNK_LINES]
            copy.write(chunk.to_csv(columns=STAGING_COLUMNS, header=False, index=False))


def replace_dataset(session: Session, dataset: Dataset, lines: pd.DataFrame) -> None:
    """Store the dataset and rebuild its star schema."""
    for model in (FactOrderLine, DimProduct, DimCustomer, StagingOrderLine):
        session.execute(delete(model).where(model.dataset_key == dataset.key))
    session.execute(delete(Dataset).where(Dataset.key == dataset.key))
    session.add(dataset)
    session.flush()
    _copy(session, lines.assign(dataset_key=dataset.key, line_number=range(1, len(lines) + 1)))
    for statement in BUILD_SQL.read_text(encoding="utf-8").split(";\n"):
        if statement.strip():
            session.execute(text(statement), {"dataset_key": dataset.key})
