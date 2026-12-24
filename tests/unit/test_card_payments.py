"""Reading the table of Bangladesh Bank."""

import pytest

from intel_lab.context.card_payments import parse_months
from intel_lab.core.errors import DomainError

TABLE = """
        Month      ATM           POS          e-Commerce     CRM           Total
        Sep-26   10   100.10   5   50.00   4   40.05   1   10.00   20   200.15
        Oct-26   10   100.10   5   50.00   4   40.05   1   10.00   20   200.16
        Note: Amounts in million taka
"""


def test_rows_become_months_and_rounding_is_accepted() -> None:
    september, october = parse_months(TABLE)
    assert (september.month.isoformat(), october.month.isoformat()) == ("2026-09-01", "2026-10-01")
    assert (october.online.number, october.online.amount) == (4, 40.05)


def test_parts_must_add_up() -> None:
    with pytest.raises(DomainError, match="Sep-26"):
        parse_months(TABLE.replace("200.15", "300.15"))


def test_a_new_layout_is_reported_rather_than_read_wrongly() -> None:
    with pytest.raises(DomainError, match="layout"):
        parse_months("Sep-26  10  100.10")
