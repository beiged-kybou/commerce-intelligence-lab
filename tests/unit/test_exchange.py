"""What R may and may not add to the results."""

from pathlib import Path

import pytest

from intel_lab.analysis.delivery import DeliveryReport, DeliveryTotals
from intel_lab.core.errors import DomainError
from intel_lab.exports import exchange

HEADER = "data_sha256,kind,name,value,low,high\n"
REPORT = DeliveryReport(
    totals=DeliveryTotals(
        orders=3,
        late_share=1 / 3,
        median_days=9,
        slowest_tenth_days=11,
        median_promised_days=9,
        median_handover_days=1,
        median_transport_days=8,
    ),
    months=[],
    regions=[],
    reviews=[],
)


@pytest.fixture(autouse=True)
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Give R's results a folder of their own."""
    monkeypatch.setattr(exchange, "R_RESULTS", tmp_path)
    return tmp_path


def write_result(folder: Path, late_share: float) -> None:
    """Save a result the way the R script does."""
    rows = f"abc,check,late_share,{late_share},,\nabc,odds,slow_handover,2.3,2.1,2.4\n"
    (folder / "shop_delivery.csv").write_text(HEADER + rows, encoding="utf-8")


def test_agreeing_results_are_used(folder: Path) -> None:
    write_result(folder, 1 / 3)
    (factor,) = exchange.read_late_factors("shop", "abc", REPORT)
    assert (factor.name, factor.odds_ratio) == ("slow_handover", 2.3)


def test_results_of_other_data_are_ignored(folder: Path) -> None:
    write_result(folder, 1 / 3)
    assert exchange.read_late_factors("shop", "newer file", REPORT) == []
    assert exchange.read_late_factors("unknown", "abc", REPORT) == []


def test_a_difference_between_r_and_python_stops_the_export(folder: Path) -> None:
    write_result(folder, 0.4)
    with pytest.raises(DomainError, match="late_share"):
        exchange.read_late_factors("shop", "abc", REPORT)
