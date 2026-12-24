"""Official statistics shown beside the datasets."""

from typing import Any

from fastapi import APIRouter

from intel_lab.api.envelope import Envelope, wrap
from intel_lab.context.card_payments import CardPayments, read_saved

router = APIRouter(prefix="/context", tags=["context"])


@router.get("/bangladesh-card-payments", response_model=Envelope[CardPayments])
def read_card_payments() -> dict[str, Any]:
    """Return monthly card payments in Bangladesh."""
    return wrap(read_saved())
