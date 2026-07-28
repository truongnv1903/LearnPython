"""Database configuration shared by the API, Alembic, and maintenance scripts."""

from __future__ import annotations

import os

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import sessionmaker


def normalize_database_url(value: str) -> str:
    """Use SQLAlchemy's psycopg v3 driver for common hosted Postgres URLs."""
    if value.startswith("postgres://"):
        return value.replace("postgres://", "postgresql+psycopg://", 1)
    if value.startswith("postgresql://"):
        return value.replace("postgresql://", "postgresql+psycopg://", 1)
    return value


DATABASE_URL = normalize_database_url(
    os.getenv("DATABASE_URL", "sqlite:///./python_school.db").strip()
)
DATABASE_INFO = make_url(DATABASE_URL)
IS_SQLITE = DATABASE_URL.startswith("sqlite")
IS_POSTGRES = DATABASE_INFO.get_backend_name() == "postgresql"
DATABASE_HOST = (DATABASE_INFO.host or "").lower()
IS_NEON = DATABASE_HOST.endswith(".neon.tech")
IS_NEON_POOLER = IS_NEON and "-pooler." in DATABASE_HOST
DATABASE_SSLMODE = str(DATABASE_INFO.query.get("sslmode", "")).lower()

engine_options: dict[str, object] = {
    "pool_pre_ping": True,
    "hide_parameters": True,
}
if IS_SQLITE:
    engine_options["connect_args"] = {"check_same_thread": False}
else:
    # Production uses Neon's direct TLS endpoint. SQLAlchemy owns the small
    # application-side pool; this also keeps session advisory locks used during
    # deployment away from PgBouncer transaction-pooling semantics.
    engine_options |= {
        "pool_size": int(os.getenv("DB_POOL_SIZE", "5")),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "2")),
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE_SECONDS", "300")),
        "pool_timeout": int(os.getenv("DB_POOL_TIMEOUT_SECONDS", "10")),
        "pool_use_lifo": True,
        "connect_args": {
            "connect_timeout": int(
                os.getenv("DB_CONNECT_TIMEOUT_SECONDS", "10")
            ),
            "application_name": os.getenv(
                "DB_APPLICATION_NAME", "python-school-api"
            ),
        },
    }

engine: Engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


if IS_SQLITE:

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
