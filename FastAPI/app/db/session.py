"""SQLAlchemy 2.x engine and session factory targeting Neon bus_booking_db."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_engine = None
_SessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_engine(
            settings.effective_database_url,
            pool_pre_ping=True,
            pool_size=4,
            max_overflow=4,
            pool_recycle=300,
        )
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    factory = get_session_factory()
    db = factory()
    try:
        yield db
    finally:
        db.close()


def check_db_ready() -> tuple[bool, str]:
    try:
        with get_engine().connect() as conn:
            db_name = conn.execute(text("SELECT current_database()")).scalar_one()
        return db_name == "bus_booking_db", f"connected:{db_name}"
    except Exception as exc:  # noqa: BLE001
        return False, f"db_error:{type(exc).__name__}"
