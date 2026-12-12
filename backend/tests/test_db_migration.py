"""Prueba la migración aditiva de la tabla tickets de T-2.1 a Inbox."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import Session

from backend.app.db.models import Ticket
from backend.app.db.session import init_db

OLD_SCHEMA = """
CREATE TABLE tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject VARCHAR(120) NOT NULL,
    description TEXT NOT NULL,
    product VARCHAR(50) NOT NULL,
    severity VARCHAR(10) NOT NULL,
    urgency VARCHAR(10) NOT NULL,
    frustration VARCHAR(10) NOT NULL,
    team VARCHAR(100) NOT NULL,
    classifier VARCHAR(20) NOT NULL,
    created_at DATETIME NOT NULL
)
"""


def test_init_db_migrates_a_t2_1_ticket_table(tmp_path: Path) -> None:
    db_path = tmp_path / "legacy.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    try:
        with engine.begin() as connection:
            connection.execute(text(OLD_SCHEMA))
            connection.execute(
                text(
                    "INSERT INTO tickets ("
                    "subject, description, product, severity, urgency, frustration, "
                    "team, classifier, created_at"
                    ") VALUES ("
                    ":subject, :description, :product, :severity, :urgency, "
                    ":frustration, :team, :classifier, :created_at"
                    ")"
                ),
                {
                    "subject": "Cannot access archived documents",
                    "description": "The archive module returns an error.",
                    "product": "Archive",
                    "severity": "high",
                    "urgency": "low",
                    "frustration": "medium",
                    "team": "Support",
                    "classifier": "groq",
                    "created_at": "2026-01-01 10:00:00.000000",
                },
            )

        init_db(engine)
        init_db(engine)

        columns = {column["name"] for column in inspect(engine).get_columns("tickets")}
        assert {
            "code",
            "priority",
            "status",
            "decision",
            "received_at",
            "reviewed_at",
            "suggestion_product",
            "suggestion_severity",
            "suggestion_urgency",
            "suggestion_frustration",
        } <= columns
        indexes = {index["name"] for index in inspect(engine).get_indexes("tickets")}
        assert "ix_tickets_code" in indexes

        with Session(engine) as session:
            ticket = session.scalar(select(Ticket))
            assert ticket is not None
            assert ticket.code == "TCK-0001"
            assert ticket.status == "waiting"
            assert ticket.priority == "high"
            assert ticket.decision is None
            assert ticket.reviewed_at is None
            assert ticket.received_at is not None
            assert ticket.suggestion_product == "Archive"
            assert ticket.suggestion_severity == "high"
            assert ticket.suggestion_urgency == "low"
            assert ticket.suggestion_frustration == "medium"
    finally:
        engine.dispose()
