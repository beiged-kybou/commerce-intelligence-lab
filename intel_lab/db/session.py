"""Creates the database engine and hands out sessions."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from intel_lab.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Return the shared engine; stale connections are replaced automatically."""
    return create_engine(get_settings().database_url, pool_pre_ping=True)


def new_session() -> Session:
    """Open a session that the caller must close."""
    return sessionmaker(get_engine(), expire_on_commit=False)()


def session_per_request() -> Iterator[Session]:
    """Yield one session per request and commit it only if nothing failed."""
    with new_session() as session, session.begin():
        yield session
