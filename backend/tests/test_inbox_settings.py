"""Pruebas de los ajustes persistidos de la Inbox."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import REPO_ROOT, Settings
from backend.app.db.models import InboxSettings, Ticket
from backend.app.main import app
from backend.app.services import classifier as classifier_service
from backend.app.services import settings as settings_service

client = TestClient(app)

VALID_PAYLOAD = {
    "subject": "Backup failed last night",
    "description": "The nightly backup failed and finance cannot work today.",
}
CLASSIFICATION = {
    "product": "Backup",
    "severity": "high",
    "urgency": "high",
    "frustration": "medium",
}


class FakeClassifier:
    def classify(self, subject: str, description: str) -> dict[str, str]:
        return dict(CLASSIFICATION)


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "llm_api_key": "",
        "ollama_enabled": False,
        "render": False,
        "tfidf_train_path": REPO_ROOT / "ml" / "data" / "processed" / "train.csv",
        "default_classifier": "groq",
        "default_fallback_to_tfidf": True,
    }
    values.update(overrides)
    return Settings(**values)


def test_get_settings_returns_configuration_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    current = make_settings(llm_api_key="", ollama_enabled=False)
    monkeypatch.setattr(classifier_service, "settings", current)
    monkeypatch.setattr(settings_service, "app_settings", current)

    response = client.get("/api/settings")

    assert response.status_code == 200
    assert response.json() == {
        "classifier": "groq",
        "fallback_to_tfidf": True,
        "available": {"groq": False, "tfidf": True, "qwen": False},
    }


def test_put_settings_persists_and_affects_next_ticket(
    monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    current = make_settings(llm_api_key="test-key", ollama_enabled=True)
    monkeypatch.setattr(classifier_service, "settings", current)
    monkeypatch.setattr(settings_service, "app_settings", current)

    response = client.put(
        "/api/settings",
        json={"classifier": "tfidf", "fallback_to_tfidf": False},
    )

    assert response.status_code == 200
    assert response.json() == {
        "classifier": "tfidf",
        "fallback_to_tfidf": False,
        "available": {"groq": True, "tfidf": True, "qwen": True},
    }
    stored = db_session.get(InboxSettings, 1)
    assert stored is not None
    assert stored.classifier == "tfidf"
    assert stored.fallback_to_tfidf is False

    calls: list[str] = []

    def get_classifier(name: str) -> FakeClassifier:
        calls.append(name)
        return FakeClassifier()

    monkeypatch.setattr(classifier_service, "get_classifier", get_classifier)

    created = client.post("/api/tickets", json=VALID_PAYLOAD)

    assert created.status_code == 201
    assert created.json()["classifier"] == "tfidf"
    assert calls == ["tfidf"]


def test_put_settings_accepts_available_qwen(
    monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    current = make_settings(llm_api_key="", ollama_enabled=True, render=False)
    monkeypatch.setattr(classifier_service, "settings", current)
    monkeypatch.setattr(settings_service, "app_settings", current)

    response = client.put(
        "/api/settings",
        json={"classifier": "qwen", "fallback_to_tfidf": True},
    )

    assert response.status_code == 200
    assert response.json()["classifier"] == "qwen"
    assert response.json()["available"]["qwen"] is True
    stored = db_session.get(InboxSettings, 1)
    assert stored is not None
    assert stored.classifier == "qwen"

    monkeypatch.setattr(
        classifier_service, "get_classifier", lambda name: FakeClassifier()
    )
    created = client.post("/api/tickets", json=VALID_PAYLOAD)

    assert created.status_code == 201
    assert created.json()["classifier"] == "qwen"


def test_put_settings_rejects_unavailable_qwen(
    monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    current = make_settings(llm_api_key="", ollama_enabled=False, render=False)
    monkeypatch.setattr(classifier_service, "settings", current)
    monkeypatch.setattr(settings_service, "app_settings", current)

    response = client.put(
        "/api/settings",
        json={"classifier": "qwen", "fallback_to_tfidf": True},
    )

    assert response.status_code == 422
    assert "qwen" in response.json()["detail"]
    assert db_session.get(InboxSettings, 1) is None


def test_put_settings_rejects_unknown_classifier(db_session: Session) -> None:
    response = client.put(
        "/api/settings",
        json={"classifier": "banana", "fallback_to_tfidf": True},
    )

    assert response.status_code == 422
    assert db_session.scalar(select(Ticket)) is None
    assert db_session.get(InboxSettings, 1) is None
