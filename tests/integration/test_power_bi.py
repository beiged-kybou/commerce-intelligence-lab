"""The Power BI model must fit the reporting views that it reads."""

import re
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

TABLES = sorted(Path("powerbi/intel_lab.SemanticModel/definition/tables").glob("*.tmdl"))


@pytest.mark.parametrize("path", TABLES, ids=lambda path: path.stem)
def test_every_column_exists_in_its_view(session: Session, path: Path) -> None:
    definition = path.read_text(encoding="utf-8")
    (view,) = re.findall(r'Item = "(\w+)"', definition)
    used = set(re.findall(r"sourceColumn: (\w+)", definition))
    offered = session.execute(text(f"SELECT * FROM reporting.{view} LIMIT 0")).keys()
    assert used <= set(offered)


def test_the_model_was_found() -> None:
    assert len(TABLES) == 5
