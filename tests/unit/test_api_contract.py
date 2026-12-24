"""The web types are generated from web/openapi.json, so it must match the API."""

import json
from pathlib import Path

from intel_lab.main import app


def test_saved_contract_is_current() -> None:
    saved = json.loads(Path("web/openapi.json").read_text(encoding="utf-8"))
    assert saved == app.openapi(), "Run: python -m intel_lab.contract, then npm run types"
