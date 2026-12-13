"""Persistencia y reglas del flujo de tickets de la Inbox."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from ..db.models import Ticket
from .routing import team_for
from .types import ClassificationResult

_PRIORITY_RANK = {"low": 0, "medium": 1, "high": 2}
_PRIORITY_ORDER = case(
    (Ticket.priority == "high", 0),
    (Ticket.priority == "medium", 1),
    else_=2,
)


def priority_for(severity: str, urgency: str) -> str:
    """La prioridad es el mayor nivel entre severidad y urgencia."""

    return max((severity, urgency), key=lambda value: _PRIORITY_RANK[value])


def next_ticket_code(session: Session) -> str:
    """Genera el siguiente identificador público ``TCK-XXXX``."""

    highest = 0
    for code in session.scalars(select(Ticket.code)):
        if not code or not code.startswith("TCK-"):
            continue
        suffix = code[4:]
        if suffix.isdigit():
            highest = max(highest, int(suffix))
    return f"TCK-{highest + 1:04d}"


def _build_ticket(
    *,
    code: str,
    subject: str,
    description: str,
    classifier: str,
    result: ClassificationResult,
    team: str,
    received_at: datetime | None = None,
) -> Ticket:
    suggestion_product = result["product"]
    suggestion_severity = result["severity"]
    suggestion_urgency = result["urgency"]
    suggestion_frustration = result["frustration"]
    timestamp = received_at or datetime.now(UTC)

    return Ticket(
        code=code,
        subject=subject,
        description=description,
        product=suggestion_product,
        severity=suggestion_severity,
        urgency=suggestion_urgency,
        frustration=suggestion_frustration,
        priority=priority_for(suggestion_severity, suggestion_urgency),
        team=team,
        classifier=classifier,
        status="waiting",
        decision=None,
        received_at=timestamp,
        reviewed_at=None,
        suggestion_product=suggestion_product,
        suggestion_severity=suggestion_severity,
        suggestion_urgency=suggestion_urgency,
        suggestion_frustration=suggestion_frustration,
        created_at=timestamp,
    )


def save_classified_ticket(
    session: Session,
    *,
    subject: str,
    description: str,
    classifier: str,
    result: ClassificationResult,
    team: str,
) -> Ticket:
    """Guarda en la base de datos un ticket ya clasificado y enrutado."""

    ticket = _build_ticket(
        code=next_ticket_code(session),
        subject=subject,
        description=description,
        classifier=classifier,
        result=result,
        team=team,
    )
    session.add(ticket)
    session.commit()
    return ticket


def create_inbox_ticket(
    session: Session,
    *,
    subject: str,
    description: str,
    classifier: str,
    result: ClassificationResult,
    team: str,
) -> Ticket:
    """Crea un ticket nuevo que entra en la cola como ``waiting``."""

    return save_classified_ticket(
        session,
        subject=subject,
        description=description,
        classifier=classifier,
        result=result,
        team=team,
    )


def list_tickets(session: Session, status: str) -> list[Ticket]:
    """Lista tickets por estado: prioridad descendente y antigüedad ascendente."""

    statement = (
        select(Ticket)
        .where(Ticket.status == status)
        .order_by(_PRIORITY_ORDER, Ticket.received_at.asc(), Ticket.id.asc())
    )
    return list(session.scalars(statement))


def get_ticket_by_code(session: Session, code: str) -> Ticket | None:
    """Busca un ticket por su identificador público."""

    return session.scalar(select(Ticket).where(Ticket.code == code))


def triage_ticket(
    session: Session,
    ticket: Ticket,
    *,
    decision: str,
    corrections: ClassificationResult | None = None,
) -> Ticket:
    """Marca un ticket como triaged, aplicando la corrección si la hay."""

    if corrections is not None:
        ticket.product = corrections["product"]
        ticket.severity = corrections["severity"]
        ticket.urgency = corrections["urgency"]
        ticket.frustration = corrections["frustration"]

    ticket.priority = priority_for(ticket.severity, ticket.urgency)
    ticket.team = team_for(ticket.product)
    ticket.status = "triaged"
    ticket.decision = decision
    ticket.reviewed_at = datetime.now(UTC)

    session.add(ticket)
    session.commit()
    return ticket
