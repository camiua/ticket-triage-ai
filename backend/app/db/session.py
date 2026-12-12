"""Conexión a la base de datos y sesiones de SQLAlchemy (T-2.1, D-13)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker

from ..config import settings
from .models import Base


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


def init_db(target_engine: Engine | None = None) -> None:
    """Crea la base de datos SQLite y sus tablas si no existen."""

    bind = target_engine or engine
    _ensure_sqlite_directory(bind.url)
    Base.metadata.create_all(bind=bind)
