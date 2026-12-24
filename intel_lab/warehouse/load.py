"""Replaces the warehouse rows of one dataset in a single transaction."""

from pathlib import Path
from typing import cast

import pandas as pd
import psycopg
from psycopg.sql import SQL, Identifier
from sqlalchemy import Table, delete, text
from sqlalchemy.orm import Session

from intel_lab.db.base import Base
from intel_lab.models import (
    Dataset,
    DimCustomer,
    DimProduct,
    FactDelivery,
    FactLead,
    FactOrderLine,
    StagingOrderLine,
)

BUILD_SQL = Path(__file__).with_name("sql") / "build.sql"
CHUNK_LINES = 100_000

# Rows of the facts that a dataset may have besides order lines.
ExtraFacts = dict[type[Base], pd.DataFrame]
OWNED_TABLES = (
    FactOrderLine,
    FactDelivery,
    FactLead,
    DimProduct,
    DimCustomer,
    StagingOrderLine,
)


def _as_plain_utc(rows: pd.DataFrame) -> pd.DataFrame:
    """Write moments without an offset, which is many times faster."""
    rows = rows.copy()
    for name in rows.select_dtypes("datetimetz"):
        rows[name] = rows[name].dt.tz_convert("UTC").dt.tz_localize(None)
    return rows


def _copy(session: Session, model: type[Base], rows: pd.DataFrame) -> None:
    """Stream rows into a table as CSV, far faster than single inserts."""
    table = cast(Table, model.__table__)
    columns = [column.name for column in table.columns]
    connection = cast(psycopg.Connection, session.connection().connection.driver_connection)
    statement = SQL("COPY {} ({}) FROM STDIN (FORMAT csv)").format(
        Identifier(table.name), SQL(", ").join(map(Identifier, columns))
    )
    connection.execute("SET LOCAL TIME ZONE 'UTC'")
    rows = _as_plain_utc(rows)
    with connection.cursor() as cursor, cursor.copy(statement) as copy:
        for start in range(0, len(rows), CHUNK_LINES):
            chunk = rows.iloc[start : start + CHUNK_LINES]
            copy.write(chunk.to_csv(columns=columns, header=False, index=False))


def replace_dataset(
    session: Session, dataset: Dataset, lines: pd.DataFrame, extra: ExtraFacts | None = None
) -> None:
    """Store the dataset, rebuild its star schema and add its extra facts."""
    for model in OWNED_TABLES:
        session.execute(delete(model).where(model.dataset_key == dataset.key))
    session.execute(delete(Dataset).where(Dataset.key == dataset.key))
    session.add(dataset)
    session.flush()
    numbered = lines.assign(dataset_key=dataset.key, line_number=range(1, len(lines) + 1))
    _copy(session, StagingOrderLine, numbered)
    for statement in BUILD_SQL.read_text(encoding="utf-8").split(";\n"):
        if statement.strip():
            session.execute(text(statement), {"dataset_key": dataset.key})
    for facts, rows in (extra or {}).items():
        _copy(session, facts, rows.assign(dataset_key=dataset.key))
