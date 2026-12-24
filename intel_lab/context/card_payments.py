"""Reads the monthly card payment table of Bangladesh Bank.

The bank publishes about the latest 15 months and replaces the file. Months read before are kept,
so the series grows with every update.
"""

import json
import re
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path

import yaml
from pydantic import BaseModel
from pypdf import PdfReader

from intel_lab.core.config import get_settings
from intel_lab.core.errors import DomainError, NotFoundError

CONFIG_PATH = Path("configs/context/bangladesh_card_payments.yaml")
RESULT_PATH = Path("web/public/results/bangladesh_card_payments.json")
TIMEOUT_SECONDS = 60
# "Oct-26", then number and amount for: ATM, shops, online, cash recyclers, total.
ROW = re.compile(r"^ *([A-Z][a-z]{2}-\d{2})((?: +[\d.]+){10}) *$", re.MULTILINE)
# Printed amounts are rounded, so a total may differ from its parts by a little.
ROUNDING = 0.05


class Source(BaseModel):
    """Where the table comes from and how to read it."""

    title: str
    publisher: str
    source_uri: str
    place_in_source: str
    file_name: str
    unit: str


class Volume(BaseModel):
    """How many payments and how much money, in million taka."""

    number: int
    amount: float


class CardMonth(BaseModel):
    """One month. Machines that also take in cash count apart from ordinary ATMs."""

    month: date
    atm: Volume
    shops: Volume
    online: Volume
    cash_recyclers: Volume


class CardPayments(BaseModel):
    """The whole series with its source."""

    source: Source
    # The day the bank made the file, and the day we read it.
    published_on: date
    retrieved_on: date
    months: list[CardMonth]


def parse_months(text: str) -> list[CardMonth]:
    """Read the rows of the table and check each against its printed total."""
    months = []
    for label, columns in ROW.findall(text):
        values = [float(value) for value in columns.split()]
        volumes = [
            Volume(number=int(values[i]), amount=values[i + 1]) for i in range(0, len(values), 2)
        ]
        *parts, total = volumes
        if (
            sum(part.number for part in parts) != total.number
            or abs(sum(part.amount for part in parts) - total.amount) > ROUNDING
        ):
            raise DomainError("total_differs", f"The parts of {label} do not add up to its total.")
        atm, shops, online, cash_recyclers = parts
        month = datetime.strptime(label, "%b-%y").date()
        months.append(
            CardMonth(
                month=month, atm=atm, shops=shops, online=online, cash_recyclers=cash_recyclers
            )
        )
    if not months:
        raise DomainError("table_unreadable", "The table was not found. Its layout may be new.")
    return months


def read_saved() -> CardPayments:
    """Return the series as last saved."""
    if not RESULT_PATH.exists():
        raise NotFoundError("context_missing", "Run: python -m intel_lab context")
    return CardPayments.model_validate_json(RESULT_PATH.read_text(encoding="utf-8"))


def update() -> CardPayments:
    """Download the current table and add its months to the saved series. New values win."""
    source = Source.model_validate(yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")))
    path = get_settings().data_root / source.file_name
    with urllib.request.urlopen(source.source_uri, timeout=TIMEOUT_SECONDS) as response:
        path.write_bytes(response.read())
    pdf = PdfReader(path)
    created = pdf.metadata.creation_date if pdf.metadata else None
    saved = read_saved().months if RESULT_PATH.exists() else []
    found = parse_months(pdf.pages[0].extract_text(extraction_mode="layout"))
    by_month = {row.month: row for row in [*saved, *found]}
    result = CardPayments(
        source=source,
        published_on=(created or datetime.now(UTC)).date(),
        retrieved_on=datetime.now(UTC).date(),
        months=[by_month[month] for month in sorted(by_month)],
    )
    text = json.dumps(result.model_dump(mode="json"), separators=(",", ":"), ensure_ascii=False)
    RESULT_PATH.write_text(text + "\n", encoding="utf-8", newline="\n")
    return result
