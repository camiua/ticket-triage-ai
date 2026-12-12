"""Pruebas de T-2.1: los tickets clasificados se guardan en SQLite."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

from backend.app.db.models import Ticket
from backend.app.db.session import get_session, init_db
from backend.app.main import app
from backend.app.services import classifier as classifier_service

client = TestClient(app)

VALID_PAYLOAD = {
    "subject": "Cannot access archived documents",
    "description": "Since this morning the archive module returns an error for everyone.",
}
VALID_RESULT = {
    "product": "Archive",
    "severity": "low",
    "urgency": "low",
    "frustration": "low",
}
EXPECTED_RESPONSE = {**VALID_RESULT, "team": "Support"}


class FakeClassifier:
    def __init__(self) -> None:
        self.calls = 0

    def classify(self, subject: str, description: str) -> dict[str, str]:
        self.calls += 1
        return dict(VALID_RESULT)


def install_fake_classifier(monkeypatch: pytest.MonkeyPatch) -> FakeClassifier:
    fake = FakeClassifier()
    monkeypatch.setattr(classifier_service, "get_classifier", lambda name: fake)
    return fake


def stored_tickets(session: Session) -> list[Ticket]:
    return list(session.scalars(select(Ticket)))


def test_classify_persists_the_ticket(
    monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    install_fake_classifier(monkeypatch)

    response = client.post("/api/tickets/classify", json=VALID_PAYLOAD)

    assert response.status_code == 200
    assert response.json() == EXPECTED_RESPONSE
    tickets = stored_tickets(db_session)
    assert len(tickets) == 1
    ticket = tickets[0]
    assert ticket.id is not None
    assert ticket.subject == VALID_PAYLOAD["subject"]
    assert ticket.description == VALID_PAYLOAD["description"]
    assert ticket.product == VALID_RESULT["product"]
    assert ticket.severity == VALID_RESULT["severity"]
    assert ticket.urgency == VALID_RESULT["urgency"]
    assert ticket.frustration == VALID_RESULT["frustration"]
    assert ticket.team == "Support"
    assert ticket.classifier == "groq"
    assert ticket.code == "TCK-0001"
    assert ticket.status == "waiting"
    assert ticket.priority == "low"
    assert ticket.decision is None
    assert ticket.suggestion_product == VALID_RESULT["product"]
    assert ticket.suggestion_severity == VALID_RESULT["severity"]
    assert ticket.suggestion_urgency == VALID_RESULT["urgency"]
    assert ticket.suggestion_frustration == VALID_RESULT["frustration"]
    assert ticket.received_at is not None
    assert ticket.created_at is not None

    inbox = client.get("/api/tickets?status=waiting")
    assert inbox.status_code == 200
    assert [item["id"] for item in inbox.json()] == [ticket.code]


def test_each_classification_creates_a_new_ticket(
    monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    fake = install_fake_classifier(monkeypatch)

    first = client.post("/api/tickets/classify", json=VALID_PAYLOAD)
    second = client.post("/api/tickets/classify", json=VALID_PAYLOAD)

    assert first.status_code == 200
    assert second.status_code == 200
    assert fake.calls == 2
    tickets = stored_tickets(db_session)
    assert len(tickets) == 2
    assert {ticket.code for ticket in tickets} == {"TCK-0001", "TCK-0002"}


def test_invalid_ticket_is_not_persisted(db_session: Session) -> None:
    response = client.post(
        "/api/tickets/classify",
        json={"subject": "Hi", "description": VALID_PAYLOAD["description"]},
    )

    assert response.status_code == 422
    assert stored_tickets(db_session) == []


def test_commit_error_returns_500_and_rolls_back(
    monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    install_fake_classifier(monkeypatch)
    commit_mock = Mock(side_effect=RuntimeError("commit failed"))
    rollback_mock = Mock(wraps=db_session.rollback)
    monkeypatch.setattr(db_session, "commit", commit_mock)
    monkeypatch.setattr(db_session, "rollback", rollback_mock)

    def override_session() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_session] = override_session

    response = client.post("/api/tickets/classify", json=VALID_PAYLOAD)

    assert response.status_code == 500
    assert response.json() == {"detail": "Error interno del servidor."}
    assert "product" not in response.json()
    commit_mock.assert_called_once()
    rollback_mock.assert_called_once()
    assert stored_tickets(db_session) == []


def test_init_db_creates_the_sqlite_file_and_table(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "triageai.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    try:
        init_db(engine)

        assert db_path.parent.is_dir()
        assert "tickets" in inspect(engine).get_table_names()
    finally:
        engine.dispose()
