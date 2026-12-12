"""Pruebas de carga de los 40 tickets de demostración de la Inbox."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.db.models import Ticket
from backend.app.services.demo import load_demo_tickets

NOW = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def as_utc(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def test_demo_seed_loads_40_tickets_with_expected_states(
    db_session: Session,
) -> None:
    loaded = load_demo_tickets(db_session, now=NOW)

    assert loaded == 40
    db_session.expire_all()
    tickets = list(db_session.scalars(select(Ticket).order_by(Ticket.code)))
    assert len(tickets) == 40
    assert Counter(ticket.status for ticket in tickets) == {
        "waiting": 25,
        "triaged": 15,
    }
    assert all(ticket.classifier == "groq" for ticket in tickets)

    first = tickets[0]
    assert first.code == "TCK-0101"
    assert first.status == "triaged"
    assert first.decision == "confirmed"
    assert first.product == "Documents"
    assert first.suggestion_product == "Documents"
    assert as_utc(first.received_at) == NOW - timedelta(minutes=485)
    assert first.reviewed_at is not None
    assert as_utc(first.reviewed_at) >= as_utc(first.received_at)
    assert as_utc(first.reviewed_at) <= NOW

    corrected = next(ticket for ticket in tickets if ticket.code == "TCK-0102")
    assert corrected.status == "triaged"
    assert corrected.decision == "corrected"
    assert corrected.product == "Documents"
    assert corrected.severity == "low"
    assert corrected.urgency == "low"
    assert corrected.frustration == "low"
    assert corrected.suggestion_product == "Documents"
    assert corrected.suggestion_severity == "low"
    assert corrected.suggestion_urgency == "low"
    assert corrected.suggestion_frustration == "medium"

    waiting = next(ticket for ticket in tickets if ticket.code == "TCK-0116")
    assert waiting.status == "waiting"
    assert waiting.decision is None
    assert waiting.reviewed_at is None
    assert waiting.frustration == "high"
    assert waiting.suggestion_frustration == "high"


def test_demo_seed_is_idempotent(db_session: Session) -> None:
    assert load_demo_tickets(db_session, now=NOW) == 40

    assert load_demo_tickets(db_session, now=NOW) == 0
    assert db_session.scalar(select(func.count()).select_from(Ticket)) == 40


def test_demo_seed_does_not_touch_a_non_empty_database(db_session: Session) -> None:
    db_session.add(
        Ticket(
            code="TCK-9000",
            subject="Existing ticket",
            description="This ticket already existed before the demo loaded.",
            product="Archive",
            severity="low",
            urgency="low",
            frustration="low",
            priority="low",
            team="Support",
            classifier="groq",
            status="waiting",
            decision=None,
            received_at=NOW,
            reviewed_at=None,
            suggestion_product="Archive",
            suggestion_severity="low",
            suggestion_urgency="low",
            suggestion_frustration="low",
            created_at=NOW,
        )
    )
    db_session.commit()

    loaded = load_demo_tickets(db_session, now=NOW)

    assert loaded == 0
    assert db_session.scalar(select(func.count()).select_from(Ticket)) == 1
