"""Pruebas de T-2.2: enrutado producto → equipo (Contrato D, D-16)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import classifier as classifier_service
from backend.app.services import routing
from backend.app.services.labels import load_labels


@pytest.fixture(autouse=True)
def _fresh_routing_table():
    routing.load_routing.cache_clear()
    yield
    routing.load_routing.cache_clear()


@pytest.mark.parametrize("product", load_labels()["product"])
def test_every_product_has_a_team(product: str) -> None:
    team = routing.team_for(product)

    assert isinstance(team, str)
    assert team.strip()


def test_today_all_products_go_to_the_single_support_team() -> None:
    teams = {routing.team_for(p) for p in load_labels()["product"]}

    assert teams == {"Support"}


def test_missing_product_in_table_is_detected(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    incomplete = tmp_path / "routing.json"
    incomplete.write_text(json.dumps({"Archive": "Support"}), encoding="utf-8")
    monkeypatch.setattr(routing, "ROUTING_PATH", incomplete)

    with pytest.raises(routing.RoutingConfigError):
        routing.load_routing()


def test_table_change_reroutes_without_code_change(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = {p: "Support" for p in load_labels()["product"]}
    table["Backup"] = "Backup team"
    custom = tmp_path / "routing.json"
    custom.write_text(json.dumps(table), encoding="utf-8")
    monkeypatch.setattr(routing, "ROUTING_PATH", custom)

    assert routing.team_for("Backup") == "Backup team"
    assert routing.team_for("Archive") == "Support"


def test_classify_returns_the_team(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeClassifier:
        def classify(self, subject: str, description: str) -> dict[str, str]:
            return {
                "product": "Backup",
                "severity": "high",
                "urgency": "high",
                "frustration": "medium",
            }

    monkeypatch.setattr(
        classifier_service, "get_classifier", lambda name: FakeClassifier()
    )

    response = TestClient(app).post(
        "/api/tickets/classify",
        json={
            "subject": "Backup failed last night",
            "description": "The nightly backup failed and finance cannot work today.",
        },
    )

    assert response.status_code == 200
    assert response.json()["team"] == "Support"
