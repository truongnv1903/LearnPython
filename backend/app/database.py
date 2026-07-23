"""Database configuration shared by the API, Alembic, and maintenance scripts."""

from __future__ import annotations

import os

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker


def normalize_database_url(value: str) -> str:
    """Use SQLAlchemy's psycopg v3 driver for common hosted Postgres URLs."""
    if value.startswith("postgres://"):
        return value.replace("postgres://", "postgresql+psycopg://", 1)
    if value.startswith("postgresql://"):
        return value.replace("postgresql://", "postgresql+psycopg://", 1)
    return value


DATABASE_URL = normalize_database_url(
    os.getenv("DATABASE_URL", "sqlite:///./python_school.db")
)
IS_SQLITE = DATABASE_URL.startswith("sqlite")

engine_options: dict[str, object] = {
    "pool_pre_ping": True,
    "hide_parameters": True,
}
if IS_SQLITE:
    engine_options["connect_args"] = {"check_same_thread": False}
else:
    # Neon recommends pooled connections for server workloads. Keep this pool
    # deliberately small so a free database is not exhausted by one web service.
    engine_options |= {
        "pool_size": int(os.getenv("DB_POOL_SIZE", "5")),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "2")),
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE_SECONDS", "300")),
        "pool_timeout": int(os.getenv("DB_POOL_TIMEOUT_SECONDS", "10")),
    }

engine: Engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


if IS_SQLITE:

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
