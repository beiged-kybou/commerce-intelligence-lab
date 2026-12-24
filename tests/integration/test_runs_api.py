"""Starting, following and exporting runs."""

import io
from typing import Any

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from intel_lab.jobs import queue
from intel_lab.models import Dataset
from intel_lab.worker import run_once
from tests.conftest import API_KEY
from tests.shop import SHOP_KEY

HEADERS = {"X-Api-Key": API_KEY}


def _start(client: TestClient, kind: str, **params: Any) -> Any:
    """Ask for a run."""
    body = {"kind": kind, "dataset_key": SHOP_KEY, "params": params}
    return client.post("/api/v1/runs", json=body, headers=HEADERS)


def _finished(client: TestClient, kind: str, **params: Any) -> dict[str, Any]:
    """Ask for a run, do it, and return how it ended."""
    run_id = _start(client, kind, **params).json()["data"]["id"]
    run_once()
    return client.get(f"/api/v1/runs/{run_id}").json()["data"]


def test_starting_a_run_needs_the_key(client: TestClient) -> None:
    body = {"kind": "sales", "dataset_key": SHOP_KEY}
    assert client.post("/api/v1/runs", json=body).status_code == 401
    assert client.post("/api/v1/runs", json=body, headers={"X-Api-Key": "no"}).status_code == 401


def test_bad_requests_are_explained(client: TestClient) -> None:
    assert _start(client, "magic").json()["errors"][0]["code"] == "kind_unknown"
    problem = _start(client, "forecast", horizon_days=900).json()["errors"][0]
    assert problem["code"] == "params_invalid" and "horizon_days" in problem["message"]


def test_run_before_import_fails_with_a_reason(client: TestClient) -> None:
    run = _finished(client, "sales")
    assert run["status"] == "failed"
    assert "Import the dataset" in run["error"]


def test_queue_has_a_limit(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue, "QUEUE_LIMIT", 1)
    assert _start(client, "sales").status_code == 202
    assert _start(client, "sales").status_code == 409


def test_results_reach_the_snapshot_and_the_workbook(client: TestClient, shop: Dataset) -> None:
    assert _finished(client, "sales")["status"] == "succeeded"
    forecast = _finished(client, "forecast", target="orders", horizon_days=14, folds=3)
    assert forecast["status"] == "succeeded", forecast["error"]
    assert _finished(client, "scenario", title="Sale", rationale="Test")["status"] == "succeeded"

    snapshot = client.get(f"/api/v1/datasets/{SHOP_KEY}/snapshot").json()["data"]
    assert snapshot["sales"]["totals"]["orders"] == 207
    assert len(snapshot["forecasts"][0]["forecast"]) == 14
    assert snapshot["scenarios"][0]["output_label"] == "simulated_not_observed"
    assert snapshot["segments"] is None

    file = client.get(f"/api/v1/datasets/{SHOP_KEY}/report.xlsx")
    sheets = load_workbook(io.BytesIO(file.content)).sheetnames
    assert sheets[:3] == ["About", "Totals", "Months"] and "Forecast orders" in sheets


def test_health_and_metrics(client: TestClient, shop: Dataset) -> None:
    assert client.get("/health/ready").status_code == 200
    assert "intel_lab_dataset_imported_timestamp_seconds" in client.get("/metrics").text
    assert client.get("/api/v1/datasets").json()["data"][0]["key"] == SHOP_KEY
    assert client.get("/api/v1/runs").json()["data"] == []
