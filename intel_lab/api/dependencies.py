"""Values that routes ask for: a database session and proof of the API key."""

import secrets
from typing import Annotated

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from intel_lab.core.config import get_settings
from intel_lab.core.errors import AuthenticationError
from intel_lab.db.session import session_per_request

# "function" scope commits before the response is sent, so a success is never false.
SessionDep = Annotated[Session, Depends(session_per_request, scope="function")]
KeyHeader = Annotated[str | None, Security(APIKeyHeader(name="X-Api-Key", auto_error=False))]


def require_api_key(key: KeyHeader) -> None:
    """Refuse callers without the right key."""
    if key is None or not secrets.compare_digest(key.encode(), get_settings().api_key.encode()):
        raise AuthenticationError("api_key_invalid", "Send the API key in the X-Api-Key header.")
