"""Runs migrations against the database named in the application settings."""

from alembic import context

from intel_lab import models  # noqa: F401  (registers every table)
from intel_lab.db.base import Base
from intel_lab.db.session import get_engine


def run_migrations() -> None:
    """Apply the pending migrations inside one transaction."""
    with get_engine().connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
