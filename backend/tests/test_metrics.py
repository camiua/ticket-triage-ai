"""Pruebas de T-2.4: GET /api/metrics."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import metrics

client = TestClient(app)


def write_json(path: Path, data: dict) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_metrics_returns_validation_and_manual_test(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    validation = write_json(
        tmp_path / "v.json", {"dataset": "validation", "results": []}
    )
    manual = write_json(tmp_path / "m.json", {"dataset": "manual_test", "results": []})
    monkeypatch.setattr(metrics, "METRICS_VALIDATION_PATH", validation)
    monkeypatch.setattr(metrics, "METRICS_MANUAL_TEST_PATH", manual)

    response = client.get("/api/metrics")

    assert response.status_code == 200
    assert response.json()["validation"]["dataset"] == "validation"
    assert response.json()["manual_test"]["dataset"] == "manual_test"


def test_missing_metrics_file_gives_503(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(metrics, "METRICS_VALIDATION_PATH", tmp_path / "missing.json")

    response = client.get("/api/metrics")

    assert response.status_code == 503
    assert response.json()["detail"] == "Las métricas no están disponibles."


def test_real_metrics_match_experiments() -> None:
    response = client.get("/api/metrics")

    groq = next(
        row
        for row in response.json()["manual_test"]["results"]
        if row["name"] == "gpt-oss-20b (Groq)"
    )
    assert round(groq["f1_mean"], 2) == 0.75
