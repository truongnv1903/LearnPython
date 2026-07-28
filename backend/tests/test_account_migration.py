"""Alembic regression test for upgrading an existing account database."""

from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import subprocess
import sys


BACKEND_DIR = Path(__file__).resolve().parents[1]


def run_alembic(database_url: str, revision: str) -> None:
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            "alembic.ini",
            "upgrade",
            revision,
        ],
        cwd=BACKEND_DIR,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def run_alembic_downgrade(database_url: str, revision: str) -> None:
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            "alembic.ini",
            "downgrade",
            revision,
        ],
        cwd=BACKEND_DIR,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def table_columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {
        str(row[1])
        for row in connection.execute(f'PRAGMA table_info("{table}")')
    }


def test_0003_upgrade_preserves_existing_user_and_supports_rollback(tmp_path: Path):
    database_path = tmp_path / "account_migration.sqlite3"
    database_url = f"sqlite:///{database_path}"
    run_alembic(
        database_url,
        "0002_structured_course_content",
    )

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            INSERT INTO users (
                username,
                password_hash,
                full_name,
                email,
                role,
                is_active,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "legacy_teacher",
                "preserved-password-hash",
                "Giáo viên dữ liệu cũ",
                "legacy@example.test",
                "TEACHER",
                1,
                "2026-07-01 00:00:00",
            ),
        )
        connection.commit()

    run_alembic(database_url, "head")
    with sqlite3.connect(database_path) as connection:
        revision = connection.execute(
            "SELECT version_num FROM alembic_version"
        ).fetchone()
        assert revision == ("0003_account_management_rbac",)
        user = connection.execute(
            """
            SELECT username, password_hash, role, is_active,
                   must_change_password, token_version
            FROM users
            WHERE username = 'legacy_teacher'
            """
        ).fetchone()
        assert user == (
            "legacy_teacher",
            "preserved-password-hash",
            "TEACHER",
            1,
            0,
            0,
        )
        assert {
            "phone",
            "avatar_url",
            "must_change_password",
            "token_version",
            "deleted_at",
            "last_password_changed_at",
            "updated_at",
        }.issubset(table_columns(connection, "users"))
        tables = {
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert "teacher_student_assignments" in tables
        assert "account_audit_logs" in tables
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []

    run_alembic_downgrade(database_url, "0002_structured_course_content")
    with sqlite3.connect(database_path) as connection:
        revision = connection.execute(
            "SELECT version_num FROM alembic_version"
        ).fetchone()
        assert revision == ("0002_structured_course_content",)
        preserved = connection.execute(
            """
            SELECT username, password_hash, role, is_active
            FROM users
            WHERE username = 'legacy_teacher'
            """
        ).fetchone()
        assert preserved == (
            "legacy_teacher",
            "preserved-password-hash",
            "TEACHER",
            1,
        )
        assert "token_version" not in table_columns(connection, "users")
