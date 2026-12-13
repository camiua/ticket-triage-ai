"""Tablas de la base de datos (T-2.1, D-13)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base declarativa de SQLAlchemy."""


class Ticket(Base):
    """Ticket clasificado, enrutado y listo para la Inbox."""

    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(
        String(20), nullable=False, unique=True, index=True
    )
    subject: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    product: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(10), nullable=False)
    urgency: Mapped[str] = mapped_column(String(10), nullable=False)
    frustration: Mapped[str] = mapped_column(String(10), nullable=False)
    priority: Mapped[str] = mapped_column(String(10), nullable=False, default="low")
    team: Mapped[str] = mapped_column(String(100), nullable=False)
    classifier: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="waiting")
    decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        index=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    suggestion_product: Mapped[str] = mapped_column(String(50), nullable=False)
    suggestion_severity: Mapped[str] = mapped_column(String(10), nullable=False)
    suggestion_urgency: Mapped[str] = mapped_column(String(10), nullable=False)
    suggestion_frustration: Mapped[str] = mapped_column(String(10), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class InboxSettings(Base):
    """Ajustes del flujo de Inbox (una sola fila persistida)."""

    __tablename__ = "inbox_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    classifier: Mapped[str] = mapped_column(String(20), nullable=False)
    fallback_to_tfidf: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
