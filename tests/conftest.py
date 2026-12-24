"""Shared fixtures. Tests use a PostgreSQL database and source files of their own."""

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

DATA_ROOT = Path(tempfile.mkdtemp(prefix="intel_lab_tests_"))
API_KEY = "test-only-api-key-long-enough"

# Set before the application is imported, because it reads its settings at import.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://app:app@127.0.0.1:5441/intel_lab_test"
)
os.environ["API_KEY"] = API_KEY
os.environ["DATA_ROOT"] = str(DATA_ROOT)

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from intel_lab.db.base import Base
from intel_lab.db.session import new_session
from intel_lab.ingestion.pipeline import import_dataset
from intel_lab.main import app
from intel_lab.models import Dataset
from tests.shop import SHOP_KEY, write_shop_export


@pytest.fixture(scope="session")
def migrated_database() -> None:
    """Bring the test database to the latest schema once."""
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture
def session(migrated_database: None) -> Iterator[Session]:
    """Give a test an empty database and an open session."""
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with new_session() as open_session:
        open_session.execute(text(f"TRUNCATE {tables} CASCADE"))
        open_session.commit()
        yield open_session


@pytest.fixture
def shop(session: Session) -> Dataset:
    """Import a small invented shop with half a year of orders."""
    write_shop_export(DATA_ROOT)
    import_dataset(session, SHOP_KEY)
    session.commit()
    return session.get_one(Dataset, SHOP_KEY)


@pytest.fixture
def client(session: Session) -> TestClient:
    """Return an HTTP client for the application."""
    return TestClient(app)
