"""SQLite engine, session, and base model."""

from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def get_db_path() -> Path:
    raw = os.environ.get("TAB_DB_PATH")
    if raw:
        path = Path(raw)
    else:
        path = DATA_DIR / "tabs.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def get_database_url() -> str:
    return f"sqlite:///{get_db_path()}"


@event.listens_for(Engine, "connect")
def _sqlite_pragmas(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


engine = create_engine(
    get_database_url(),
    connect_args={"check_same_thread": False},
    future=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate_schema() -> None:
    """Add columns introduced after the first release, then leave existing rows intact."""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "tabs" not in inspector.get_table_names():
        return
    existing = {col["name"] for col in inspector.get_columns("tabs")}
    statements = []
    if "document" not in existing:
        statements.append("ALTER TABLE tabs ADD COLUMN document TEXT NOT NULL DEFAULT '{}'")
    if "play" not in existing:
        statements.append("ALTER TABLE tabs ADD COLUMN play VARCHAR(40) NOT NULL DEFAULT ''")
    if statements:
        with engine.begin() as conn:
            for stmt in statements:
                conn.execute(text(stmt))


def init_db() -> None:
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    migrate_schema()
