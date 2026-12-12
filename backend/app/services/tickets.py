"""Persistencia de tickets clasificados (T-2.1)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..db.models import Ticket
from .types import ClassificationResult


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

    ticket = Ticket(
        subject=subject,
        description=description,
        product=result["product"],
        severity=result["severity"],
        urgency=result["urgency"],
        frustration=result["frustration"],
        team=team,
        classifier=classifier,
    )
    session.add(ticket)
    session.commit()
    return ticket
