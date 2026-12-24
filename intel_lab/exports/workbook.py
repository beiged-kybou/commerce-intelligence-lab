"""Writes the results of a dataset as an Excel workbook for managers."""

import io
from collections.abc import Sequence

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet
from pydantic import BaseModel

from intel_lab.exports.snapshot import Snapshot

# A cell starting with one of these can run as a formula when opened in Excel.
FORMULA_PREFIXES = ("=", "+", "-", "@")
COLUMN_WIDTH = 22


def _safe_cell(value: object) -> object:
    """Neutralise text that a spreadsheet would treat as a formula."""
    is_formula = isinstance(value, str) and value.startswith(FORMULA_PREFIXES)
    return f"'{value}" if is_formula else value


def _fill_sheet(sheet: Worksheet, records: Sequence[BaseModel]) -> None:
    """Write records as a table with a bold heading row."""
    sheet.append([name.replace("_", " ").capitalize() for name in type(records[0]).model_fields])
    for position, cell in enumerate(sheet[1], start=1):
        cell.font = Font(bold=True)
        sheet.column_dimensions[get_column_letter(position)].width = COLUMN_WIDTH
    for record in records:
        sheet.append([_safe_cell(value) for value in record.model_dump(mode="json").values()])


def _tables(snapshot: Snapshot) -> dict[str, Sequence[BaseModel]]:
    """Choose the sheets. Reports that have not run leave theirs out."""
    tables: dict[str, Sequence[BaseModel]] = {}
    if snapshot.sales:
        tables["Totals"] = [snapshot.sales.totals]
        tables["Months"] = snapshot.sales.months
        tables["Regions"] = snapshot.sales.regions
    if snapshot.segments:
        tables["Customer segments"] = snapshot.segments.segments
    if snapshot.products:
        tables["Top products"] = snapshot.products.top
        tables["Growing products"] = snapshot.products.growing
        tables["Shrinking products"] = snapshot.products.shrinking
        tables["Bought together"] = snapshot.products.pairs
    if snapshot.delivery:
        tables["Delivery"] = [snapshot.delivery.totals]
        tables["Delivery by month"] = snapshot.delivery.months
        tables["Delivery by region"] = snapshot.delivery.regions
        tables["Reviews by arrival"] = snapshot.delivery.reviews
    if snapshot.late_factors:
        tables["What goes with lateness"] = snapshot.late_factors
    if snapshot.marketing:
        tables["Lead sources"] = snapshot.marketing.sources
    for report in snapshot.forecasts:
        name = report.params.target.value.replace("_", " ")
        tables[f"Forecast {name}"] = report.forecast
        tables[f"Model test {name}"] = report.scores
    tables["Left out of the data"] = snapshot.dataset.quality.exclusions
    return tables


def _about(sheet: Worksheet, snapshot: Snapshot) -> None:
    """State the source, so that the file explains itself."""
    dataset = snapshot.dataset
    sheet.column_dimensions["A"].width = COLUMN_WIDTH
    for row in (
        ("Dataset", dataset.title),
        ("Source", dataset.source_uri),
        ("Licence", dataset.license),
        ("Citation", snapshot.citation),
        ("Currency", dataset.currency),
        ("Period", f"{dataset.first_order_date} to {dataset.last_order_date}"),
        ("File checksum", dataset.file_sha256),
        ("Note", "Forecast sheets show expectations, not observed sales."),
    ):
        sheet.append(row)


def build_workbook(snapshot: Snapshot) -> bytes:
    """Return the workbook as a file."""
    workbook = Workbook()
    workbook.remove(workbook.worksheets[0])
    _about(workbook.create_sheet("About"), snapshot)
    for title, records in _tables(snapshot).items():
        if records:
            _fill_sheet(workbook.create_sheet(title), records)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
