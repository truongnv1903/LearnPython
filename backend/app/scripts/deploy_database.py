"""Serialize production migrations and seed data across concurrent builds."""

from __future__ import annotations

import time

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.database import IS_NEON_POOLER, IS_POSTGRES, IS_SQLITE, engine
from app.scripts.seed_database import main as seed_database


ADVISORY_LOCK_KEY = 7_241_202_650
LOCK_TIMEOUT_SECONDS = 900


def migrate() -> None:
    command.upgrade(Config("alembic.ini"), "head")


def main() -> None:
    if IS_SQLITE:
        migrate()
        seed_database()
        return
    if not IS_POSTGRES:
        raise RuntimeError("Deploy database chỉ hỗ trợ SQLite hoặc PostgreSQL.")
    if IS_NEON_POOLER:
        raise RuntimeError(
            "DATABASE_URL phải dùng Neon direct endpoint (không có '-pooler'). "
            "Migration dùng advisory lock theo session nên không chạy qua "
            "PgBouncer transaction pool."
        )

    deadline = time.monotonic() + LOCK_TIMEOUT_SECONDS
    with engine.connect() as connection:
        acquired = False
        while time.monotonic() < deadline:
            acquired = bool(
                connection.scalar(
                    text("SELECT pg_try_advisory_lock(:key)"),
                    {"key": ADVISORY_LOCK_KEY},
                )
            )
            # Session-level locks survive COMMIT on a direct PostgreSQL
            # connection. End the implicit transaction so the lock holder is
            # not left idle-in-transaction while Alembic and seed use their own
            # connections.
            connection.commit()
            if acquired:
                break
            time.sleep(2)
        if not acquired:
            raise TimeoutError(
                "Không lấy được PostgreSQL advisory lock cho migration sau 15 phút."
            )
        try:
            migrate()
            seed_database()
        finally:
            if acquired:
                connection.execute(
                    text("SELECT pg_advisory_unlock(:key)"),
                    {"key": ADVISORY_LOCK_KEY},
                )
                connection.commit()


if __name__ == "__main__":
    main()
