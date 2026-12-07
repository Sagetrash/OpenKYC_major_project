# noqa: EXE002
"""Database engine and session factory.

The same code runs against SQLite (local development) and managed PostgreSQL
(production, e.g. Neon) -- only DATABASE_URL changes.
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.core.config import settings

_is_sqlite = settings.DATABASE_URL.startswith("sqlite")

engine = create_engine(
    settings.DATABASE_URL,
    # SQLite needs this for FastAPI's threadpool; Postgres benefits from pre-ping
    # because serverless providers (Neon) close idle connections.
    connect_args={"check_same_thread": False} if _is_sqlite else {},
    pool_pre_ping=not _is_sqlite,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    """Create tables if they do not exist (idempotent)."""
    from backend.db import models  # noqa: F401  (registers models on Base)

    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
