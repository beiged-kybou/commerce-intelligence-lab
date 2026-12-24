"""The common shape of every JSON response."""

from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel, Field

from intel_lab.core.logging import request_id_var


class Meta(BaseModel):
    """Details about the response itself."""

    request_id: str = Field(default_factory=lambda: request_id_var.get())


class Envelope[Data](BaseModel):
    """A successful response."""

    data: Data
    meta: Meta = Field(default_factory=Meta)


class ErrorDetail(BaseModel):
    """One problem. ``code`` is stable; ``field`` names the input at fault, if any."""

    code: str
    message: str
    field: str | None = None


class ErrorEnvelope(BaseModel):
    """A failed response."""

    errors: Sequence[ErrorDetail]
    meta: Meta = Field(default_factory=Meta)


def wrap(data: Any) -> dict[str, Any]:
    """Put one result in an envelope; the route's response model validates it."""
    return {"data": data}
