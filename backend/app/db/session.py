"""Conexión a la base de datos y sesiones de SQLAlchemy (T-2.1, D-13)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Engine, create_engine, inspect, select, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker

from ..config import settings
from .models import Base, Ticket

_PRIORITY_RANK = {"low": 0, "medium": 1, "high": 2}

_TICKET_MIGRATION_COLUMNS = {
    "code": "VARCHAR(20)",
    "priority": "VARCHAR(10) NOT NULL DEFAULT 'low'",
    "status": "VARCHAR(20) NOT NULL DEFAULT 'waiting'",
    "decision": "VARCHAR(20)",
    "received_at": "DATETIME",
    "reviewed_at": "DATETIME",
    "suggestion_product": "VARCHAR(50)",
    "suggestion_severity": "VARCHAR(10)",
    "suggestion_urgency": "VARCHAR(10)",
    "suggestion_frustration": "VARCHAR(10)",
}


def _connect_args(database_url: str) -> dict[str, object]:
    if database_url.startswith("sqlite"):
        return {"check_same_thread": False}
    return {}


def build_engine(database_url: str) -> Engine:
    """Crea un motor de SQLAlchemy para la URL indicada."""

    return create_engine(database_url, connect_args=_connect_args(database_url))


def _ensure_sqlite_directory(database_url: URL) -> None:
    if database_url.get_backend_name() != "sqlite":
        return
    database = database_url.database
    if not database or database == ":memory:":
        return
    Path(database).expanduser().parent.mkdir(parents=True, exist_ok=True)


engine = build_engine(settings.database_url)
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def get_session() -> Iterator[Session]:
    """Dependencia de FastAPI que entrega una sesión y la cierra al terminar."""

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _priority_for(severity: str, urgency: str) -> str:
    return max((severity, urgency), key=lambda value: _PRIORITY_RANK[value])


def _migrate_sqlite_schema(bind: Engine) -> None:
    """Añade las columnas de Inbox a una tabla ``tickets`` de T-2.1.

    SQLAlchemy ``create_all`` no altera tablas existentes. Esta migración es
    aditiva: conserva los tickets antiguos y los deja visibles en la Inbox.
    """

    if bind.dialect.name != "sqlite" or not inspect(bind).has_table("tickets"):
        return

    existing = {column["name"] for column in inspect(bind).get_columns("tickets")}
    with bind.begin() as connection:
        for name, definition in _TICKET_MIGRATION_COLUMNS.items():
            if name not in existing:
                connection.execute(
                    text(f"ALTER TABLE tickets ADD COLUMN {name} {definition}")
                )

    with Session(bind=bind) as session:
        for ticket in session.scalars(select(Ticket)):
            ticket.code = ticket.code or f"TCK-{ticket.id:04d}"
            ticket.priority = _priority_for(ticket.severity, ticket.urgency)
            ticket.status = ticket.status or "waiting"
            ticket.received_at = (
                ticket.received_at or ticket.created_at or datetime.now(UTC)
            )
            ticket.suggestion_product = ticket.suggestion_product or ticket.product
            ticket.suggestion_severity = ticket.suggestion_severity or ticket.severity
            ticket.suggestion_urgency = ticket.suggestion_urgency or ticket.urgency
            ticket.suggestion_frustration = (
                ticket.suggestion_frustration or ticket.frustration
            )
            session.add(ticket)
        session.commit()

    with bind.begin() as connection:
        connection.execute(
            text("CREATE UNIQUE INDEX IF NOT EXISTS ix_tickets_code ON tickets (code)")
        )


def init_db(target_engine: Engine | None = None) -> None:
    """Crea la base de datos SQLite y sus tablas si no existen."""

    bind = target_engine or engine
    _ensure_sqlite_directory(bind.url)
    Base.metadata.create_all(bind=bind)
    _migrate_sqlite_schema(bind)
