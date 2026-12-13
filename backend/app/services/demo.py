"""Carga de los tickets de demostración de la Inbox."""

from __future__ import annotations

import csv
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import DEMO_TICKETS_PATH
from ..db.models import Ticket
from .routing import team_for
from .tickets import priority_for

REVIEW_DELAY_MINUTES = 5


def _row_ticket(row: dict[str, str], now: datetime) -> Ticket:
    status = row["status"].strip()
    if status not in {"waiting", "triaged"}:
        raise ValueError(f"Estado de demo no válido: {status}")

    decision = row["decision"].strip() or None
    if status == "waiting" and decision is not None:
        raise ValueError("Un ticket waiting no puede tener decisión")
    if status == "triaged" and decision not in {"confirmed", "corrected"}:
        raise ValueError("Un ticket triaged debe tener decisión")

    true_fields = {
        "product": row["true_product"],
        "severity": row["true_severity"],
        "urgency": row["true_urgency"],
        "frustration": row["true_frustration"],
    }
    predicted_fields = {
        "product": row["pred_product"],
        "severity": row["pred_severity"],
        "urgency": row["pred_urgency"],
        "frustration": row["pred_frustration"],
    }
    final_fields = predicted_fields if status == "waiting" else true_fields

    minutes_ago = int(row["minutes_ago"])
    received_at = now - timedelta(minutes=minutes_ago)
    reviewed_at = (
        min(received_at + timedelta(minutes=REVIEW_DELAY_MINUTES), now)
        if status == "triaged"
        else None
    )

    return Ticket(
        code=row["id"],
        subject=row["subject"],
        description=row["description"],
        product=final_fields["product"],
        severity=final_fields["severity"],
        urgency=final_fields["urgency"],
        frustration=final_fields["frustration"],
        priority=priority_for(final_fields["severity"], final_fields["urgency"]),
        team=team_for(final_fields["product"]),
        classifier="groq",
        status=status,
        decision=decision,
        received_at=received_at,
        reviewed_at=reviewed_at,
        suggestion_product=predicted_fields["product"],
        suggestion_severity=predicted_fields["severity"],
        suggestion_urgency=predicted_fields["urgency"],
        suggestion_frustration=predicted_fields["frustration"],
        created_at=received_at,
    )


def load_demo_tickets(
    session: Session,
    *,
    path: Path | None = None,
    now: datetime | None = None,
) -> int:
    """Carga los tickets de demo si la tabla está vacía; devuelve cuántos creó."""

    if session.scalar(select(func.count()).select_from(Ticket)):
        return 0

    source = path or DEMO_TICKETS_PATH
    current_time = now or datetime.now(UTC)

    with source.open(encoding="utf-8", newline="") as demo_file:
        tickets = [_row_ticket(row, current_time) for row in csv.DictReader(demo_file)]

    session.add_all(tickets)
    session.commit()
    return len(tickets)
