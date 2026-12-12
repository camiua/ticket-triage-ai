"""Pruebas del flujo de tickets de la Inbox (rutas y reglas)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import InboxSettings, Ticket
from backend.app.main import app
from backend.app.services import classifier as classifier_service
from backend.app.services.errors import (
    ClassifierExecutionError,
    ClassifierUnavailableError,
)

client = TestClient(app)

VALID_PAYLOAD = {
    "subject": "Backup failed last night",
    "description": "The nightly backup failed and finance cannot work today.",
}
GROQ_RESULT = {
    "product": "Backup",
    "severity": "high",
    "urgency": "medium",
    "frustration": "medium",
}
TFIDF_RESULT = {
    "product": "Archive",
    "severity": "low",
    "urgency": "low",
    "frustration": "low",
}


class FakeClassifier:
    def __init__(
        self,
        result: dict[str, str] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.result = dict(result or GROQ_RESULT)
        self.error = error
        self.calls = 0

    def classify(self, subject: str, description: str) -> dict[str, str]:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return dict(self.result)


def install_fake(
    monkeypatch: pytest.MonkeyPatch,
    *,
    result: dict[str, str] | None = None,
) -> tuple[FakeClassifier, list[str]]:
    fake = FakeClassifier(result=result)
    calls: list[str] = []

    def get_classifier(name: str) -> FakeClassifier:
        calls.append(name)
        return fake

    monkeypatch.setattr(classifier_service, "get_classifier", get_classifier)
    return fake, calls


def make_ticket(
    session: Session,
    *,
    code: str,
    status: str = "waiting",
    priority: str = "low",
    received_at: datetime | None = None,
    product: str = "Archive",
    severity: str = "low",
    urgency: str = "low",
    frustration: str = "low",
    decision: str | None = None,
    reviewed_at: datetime | None = None,
) -> Ticket:
    moment = received_at or datetime.now(UTC)
    ticket = Ticket(
        code=code,
        subject="Cannot access archived documents",
        description="Since this morning the archive module returns an error.",
        product=product,
        severity=severity,
        urgency=urgency,
        frustration=frustration,
        priority=priority,
        team="Support",
        classifier="groq",
        status=status,
        decision=decision,
        received_at=moment,
        reviewed_at=reviewed_at,
        suggestion_product=product,
        suggestion_severity=severity,
        suggestion_urgency=urgency,
        suggestion_frustration=frustration,
        created_at=moment,
    )
    session.add(ticket)
    session.commit()
    return ticket


def test_get_tickets_filters_and_orders_by_priority_then_age(
    db_session: Session,
) -> None:
    now = datetime.now(UTC)
    make_ticket(
        db_session,
        code="TCK-0001",
        priority="medium",
        received_at=now - timedelta(minutes=10),
    )
    make_ticket(
        db_session,
        code="TCK-0002",
        priority="high",
        received_at=now - timedelta(minutes=5),
    )
    make_ticket(
        db_session,
        code="TCK-0003",
        priority="high",
        received_at=now - timedelta(minutes=20),
    )
    make_ticket(
        db_session,
        code="TCK-0004",
        priority="low",
        received_at=now - timedelta(minutes=1),
    )
    make_ticket(
        db_session,
        code="TCK-0005",
        status="triaged",
        priority="high",
        decision="confirmed",
        reviewed_at=now,
    )

    response = client.get("/api/tickets?status=waiting")

    assert response.status_code == 200
    data = response.json()
    assert [ticket["id"] for ticket in data] == [
        "TCK-0003",
        "TCK-0002",
        "TCK-0001",
        "TCK-0004",
    ]
    assert all(ticket["status"] == "waiting" for ticket in data)
    assert data[0]["received_at"].endswith("Z")
    assert data[0]["suggestion"] == {
        "product": "Archive",
        "severity": "low",
        "urgency": "low",
        "frustration": "low",
    }


def test_get_tickets_can_list_triaged(db_session: Session) -> None:
    make_ticket(db_session, code="TCK-0001")
    make_ticket(
        db_session,
        code="TCK-0002",
        status="triaged",
        decision="confirmed",
        reviewed_at=datetime.now(UTC),
    )

    response = client.get("/api/tickets?status=triaged")

    assert response.status_code == 200
    assert [ticket["id"] for ticket in response.json()] == ["TCK-0002"]


def test_get_tickets_rejects_unknown_status() -> None:
    response = client.get("/api/tickets?status=done")

    assert response.status_code == 422


def test_post_ticket_classifies_and_creates_waiting_ticket(
    monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    fake, calls = install_fake(monkeypatch)

    response = client.post("/api/tickets", json=VALID_PAYLOAD)

    assert response.status_code == 201
    data = response.json()
    assert data["id"] == "TCK-0001"
    assert data["status"] == "waiting"
    assert data["product"] == GROQ_RESULT["product"]
    assert data["severity"] == GROQ_RESULT["severity"]
    assert data["urgency"] == GROQ_RESULT["urgency"]
    assert data["frustration"] == GROQ_RESULT["frustration"]
    assert data["priority"] == "high"
    assert data["team"] == "Support"
    assert data["classifier"] == "groq"
    assert data["decision"] is None
    assert data["reviewed_at"] is None
    assert data["suggestion"] == GROQ_RESULT
    assert data["received_at"].endswith("Z")
    assert calls == ["groq"]
    assert fake.calls == 1

    ticket = db_session.scalar(select(Ticket))
    assert ticket is not None
    assert ticket.code == "TCK-0001"
    assert ticket.status == "waiting"
    assert ticket.priority == "high"
    assert ticket.suggestion_product == GROQ_RESULT["product"]


@pytest.mark.parametrize(
    "error",
    [
        ClassifierUnavailableError("unavailable"),
        ClassifierExecutionError("failed"),
    ],
)
def test_post_ticket_falls_back_to_tfidf(
    monkeypatch: pytest.MonkeyPatch,
    db_session: Session,
    error: Exception,
) -> None:
    tfidf = FakeClassifier(result=TFIDF_RESULT)

    def get_classifier(name: str) -> FakeClassifier:
        if name == "groq":
            raise error
        return tfidf

    monkeypatch.setattr(classifier_service, "get_classifier", get_classifier)

    response = client.post("/api/tickets", json=VALID_PAYLOAD)

    assert response.status_code == 201
    data = response.json()
    assert data["classifier"] == "tfidf"
    assert data["product"] == TFIDF_RESULT["product"]
    assert tfidf.calls == 1
    assert db_session.scalar(select(Ticket)).classifier == "tfidf"


def test_post_ticket_returns_503_when_fallback_is_disabled(
    monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    db_session.add(InboxSettings(id=1, classifier="groq", fallback_to_tfidf=False))
    db_session.commit()

    def get_classifier(name: str) -> FakeClassifier:
        raise ClassifierUnavailableError("unavailable")

    monkeypatch.setattr(classifier_service, "get_classifier", get_classifier)

    response = client.post("/api/tickets", json=VALID_PAYLOAD)

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "El servicio de respuestas no está disponible. Inténtalo de nuevo."
    )
    assert db_session.scalar(select(Ticket)) is None


def test_post_ticket_uses_configured_qwen(
    monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    db_session.add(InboxSettings(id=1, classifier="qwen", fallback_to_tfidf=True))
    db_session.commit()
    install_fake(monkeypatch)

    response = client.post("/api/tickets", json=VALID_PAYLOAD)

    assert response.status_code == 201
    assert response.json()["classifier"] == "qwen"


def test_post_ticket_rejects_invalid_payload(db_session: Session) -> None:
    response = client.post(
        "/api/tickets",
        json={"subject": "Hi", "description": VALID_PAYLOAD["description"]},
    )

    assert response.status_code == 422
    assert db_session.scalar(select(Ticket)) is None


def test_patch_confirms_and_triages_ticket(db_session: Session) -> None:
    make_ticket(db_session, code="TCK-0301")

    response = client.patch("/api/tickets/TCK-0301", json={"decision": "confirmed"})

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "triaged"
    assert data["decision"] == "confirmed"
    assert data["product"] == "Archive"
    assert data["suggestion"] == {
        "product": "Archive",
        "severity": "low",
        "urgency": "low",
        "frustration": "low",
    }
    assert data["reviewed_at"] is not None
    assert data["reviewed_at"].endswith("Z")

    db_session.expire_all()
    ticket = db_session.scalar(select(Ticket))
    assert ticket is not None
    assert ticket.status == "triaged"
    assert ticket.decision == "confirmed"
    assert ticket.reviewed_at is not None


def test_patch_corrects_recalculates_and_keeps_suggestion(
    db_session: Session,
) -> None:
    make_ticket(db_session, code="TCK-0302")

    response = client.patch(
        "/api/tickets/TCK-0302",
        json={
            "decision": "corrected",
            "product": "Backup",
            "severity": "high",
            "urgency": "medium",
            "frustration": "high",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "triaged"
    assert data["decision"] == "corrected"
    assert data["product"] == "Backup"
    assert data["severity"] == "high"
    assert data["urgency"] == "medium"
    assert data["frustration"] == "high"
    assert data["priority"] == "high"
    assert data["team"] == "Support"
    assert data["suggestion"] == {
        "product": "Archive",
        "severity": "low",
        "urgency": "low",
        "frustration": "low",
    }

    db_session.expire_all()
    ticket = db_session.scalar(select(Ticket))
    assert ticket is not None
    assert ticket.product == "Backup"
    assert ticket.priority == "high"
    assert ticket.team == "Support"
    assert ticket.suggestion_product == "Archive"


def test_patch_rejects_invalid_labels(db_session: Session) -> None:
    make_ticket(db_session, code="TCK-0303")

    response = client.patch(
        "/api/tickets/TCK-0303",
        json={
            "decision": "corrected",
            "product": "Nope",
            "severity": "high",
            "urgency": "high",
            "frustration": "high",
        },
    )

    assert response.status_code == 422
    db_session.expire_all()
    assert db_session.scalar(select(Ticket)).status == "waiting"


def test_patch_requires_all_correction_fields(db_session: Session) -> None:
    make_ticket(db_session, code="TCK-0304")

    response = client.patch(
        "/api/tickets/TCK-0304",
        json={"decision": "corrected", "product": "Backup"},
    )

    assert response.status_code == 422


def test_patch_confirmed_rejects_correction_fields(db_session: Session) -> None:
    make_ticket(db_session, code="TCK-0305")

    response = client.patch(
        "/api/tickets/TCK-0305",
        json={"decision": "confirmed", "product": "Backup"},
    )

    assert response.status_code == 422


def test_patch_unknown_ticket_returns_404() -> None:
    response = client.patch("/api/tickets/TCK-9999", json={"decision": "confirmed"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket no encontrado."
