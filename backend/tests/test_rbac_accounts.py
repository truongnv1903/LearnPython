"""Integration and security tests for account-management RBAC.

The course tests keep their original seeded database.  Every test in this file
runs inside an outer transaction while request sessions use SAVEPOINTs, so API
handlers may call ``commit()`` without leaking account mutations to another
test.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import os
from typing import Any, Iterator

import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session


os.environ["DATABASE_URL"] = os.getenv(
    "API_TEST_DATABASE_URL",
    f"sqlite:////private/tmp/python_school_api_tests_{os.getpid()}.db",
)
os.environ["JWT_SECRET_KEY"] = "test-only-secret"
os.environ["INITIAL_ADMIN_USERNAME"] = "admin01"
os.environ["INITIAL_ADMIN_FULL_NAME"] = "Quản trị viên kiểm thử"
os.environ["INITIAL_ADMIN_PASSWORD"] = "TestAdmin!2026"
os.environ["INITIAL_ADMIN_EMAIL"] = "admin01@example.test"
os.environ["DEMO_TEACHER_PASSWORD"] = "TestTeacher!2026"
os.environ["DEMO_STUDENT_PASSWORD"] = "TestStudent!2026"

from app.account_management import _protect_admin_invariant
from app.auth import JWT_SECRET, db_session
from app.database import engine
from app.main import app, bootstrap_database
from app.models import (
    AccountAuditLog,
    Exercise,
    ExerciseType,
    Role,
    Submission,
    SubmissionStatus,
    User,
)


ADMIN_PASSWORD = "TestAdmin!2026"
TEACHER_PASSWORD = "TestTeacher!2026"
STUDENT_PASSWORD = "TestStudent!2026"
NEW_PASSWORD = "NewSecure!2026"

bootstrap_database()
client = TestClient(app)


@pytest.fixture
def isolated_connection() -> Iterator[Connection]:
    """Let committed API requests remain rollback-able at test teardown."""
    connection = engine.connect()
    outer_transaction = connection.begin()

    def override_db_session():
        with Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
        ) as session:
            yield session

    app.dependency_overrides[db_session] = override_db_session
    try:
        yield connection
    finally:
        app.dependency_overrides.pop(db_session, None)
        if outer_transaction.is_active:
            outer_transaction.rollback()
        connection.close()


@contextmanager
def database_session(connection: Connection) -> Iterator[Session]:
    with Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    ) as session:
        yield session


def login(username: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth(username: str, password: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {login(username, password)}"}


def admin_auth() -> dict[str, str]:
    return auth("admin01", ADMIN_PASSWORD)


def account_id(connection: Connection, username: str) -> int:
    with database_session(connection) as db:
        user_id = db.scalar(select(User.id).where(User.username == username))
        assert user_id is not None
        return user_id


def create_account(
    connection: Connection,
    *,
    username: str,
    role: str,
    password: str,
    full_name: str | None = None,
    email: str | None = None,
    managed_by_teacher_id: int | None = None,
    class_name: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "username": username,
        "full_name": full_name or f"Người dùng {username}",
        "role": role,
        "password": password,
        "confirm_password": password,
        "email": email,
        "is_active": True,
    }
    if managed_by_teacher_id is not None:
        payload["managed_by_teacher_id"] = managed_by_teacher_id
    if class_name is not None:
        payload["class_name"] = class_name
    response = client.post(
        "/api/v1/accounts",
        headers=admin_auth(),
        json=payload,
    )
    assert response.status_code == 201, response.text
    result = response.json()
    assert result["id"] == account_id(connection, username)
    return result


def assert_no_secret_fields(value: Any) -> None:
    forbidden_keys = {
        "password",
        "password_hash",
        "current_password",
        "new_password",
        "confirm_password",
        "access_token",
    }
    if isinstance(value, dict):
        assert forbidden_keys.isdisjoint(value)
        for nested in value.values():
            assert_no_secret_fields(nested)
    elif isinstance(value, list):
        for nested in value:
            assert_no_secret_fields(nested)


def test_initial_admin_bootstrap_is_hashed_and_audited_without_secrets(
    isolated_connection: Connection,
):
    with database_session(isolated_connection) as db:
        admin = db.scalar(select(User).where(User.username == "admin01"))
        assert admin is not None
        assert admin.role == Role.ADMIN.value
        assert admin.password_hash != ADMIN_PASSWORD
        assert ADMIN_PASSWORD not in admin.password_hash
        audit = db.scalar(
            select(AccountAuditLog).where(
                AccountAuditLog.action == "INITIAL_ADMIN_CREATED"
            )
        )
        assert audit is not None
        serialized_audit = f"{audit.before_data or ''}{audit.after_data or ''}"
        assert ADMIN_PASSWORD not in serialized_audit
        assert "password_hash" not in serialized_audit

    response = client.get(
        "/api/v1/accounts/audit-logs",
        headers=admin_auth(),
    )
    assert response.status_code == 200
    assert_no_secret_fields(response.json())


def test_admin_lists_filters_creates_updates_and_rejects_duplicates(
    isolated_connection: Connection,
):
    teacher_id = account_id(isolated_connection, "teacher01")
    created = create_account(
        isolated_connection,
        username="scope.student",
        role=Role.STUDENT.value,
        password="ScopeStudent!2026",
        full_name="Học sinh Phạm Vi",
        email="scope.student@example.test",
        managed_by_teacher_id=teacher_id,
        class_name="Lớp 8A",
    )
    assert created["managed_by_teacher_id"] == teacher_id
    assert created["class_name"] == "Lớp 8A"
    assert_no_secret_fields(created)

    filtered = client.get(
        "/api/v1/accounts",
        headers=admin_auth(),
        params={
            "q": "phạm vi",
            "role": "STUDENT",
            "class_name": "8A",
            "status": "ACTIVE",
            "limit": 1,
            "offset": 0,
        },
    )
    assert filtered.status_code == 200
    body = filtered.json()
    assert body["total"] == 1
    assert body["items"][0]["username"] == "scope.student"
    assert body["limit"] == 1
    assert_no_secret_fields(body)

    injection_probe = client.get(
        "/api/v1/accounts",
        headers=admin_auth(),
        params={"q": "' OR 1=1 --"},
    )
    assert injection_probe.status_code == 200
    assert injection_probe.json()["total"] == 0

    updated = client.patch(
        f"/api/v1/accounts/{created['id']}",
        headers=admin_auth(),
        json={
            "full_name": "Học sinh Đã Sửa",
            "email": "scope.updated@example.test",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Học sinh Đã Sửa"

    duplicate_username = client.post(
        "/api/v1/accounts",
        headers=admin_auth(),
        json={
            "username": "scope.student",
            "full_name": "Tên Trùng",
            "role": "STUDENT",
            "password": "DuplicateUser!2026",
            "confirm_password": "DuplicateUser!2026",
        },
    )
    assert duplicate_username.status_code == 409

    duplicate_email = client.post(
        "/api/v1/accounts",
        headers=admin_auth(),
        json={
            "username": "email.duplicate",
            "full_name": "Email Trùng",
            "email": "scope.updated@example.test",
            "role": "STUDENT",
            "password": "DuplicateMail!2026",
            "confirm_password": "DuplicateMail!2026",
        },
    )
    assert duplicate_email.status_code == 409

    role_changed = client.patch(
        f"/api/v1/accounts/{created['id']}",
        headers=admin_auth(),
        json={"role": "TEACHER"},
    )
    assert role_changed.status_code == 200
    assert role_changed.json()["role"] == "TEACHER"
    assert role_changed.json()["managed_by_teacher_id"] is None
    assert role_changed.json()["class_name"] is None
    assert role_changed.json()["must_change_password"] is True

    forbidden_patch_field = client.patch(
        f"/api/v1/accounts/{created['id']}",
        headers=admin_auth(),
        json={"password": "MassAssignment!2026"},
    )
    assert forbidden_patch_field.status_code == 422


def test_admin_self_protection_and_last_admin_invariant(
    isolated_connection: Connection,
):
    admin_id = account_id(isolated_connection, "admin01")
    headers = admin_auth()

    assert (
        client.delete(
            f"/api/v1/accounts/{admin_id}",
            headers=headers,
        ).status_code
        == 409
    )
    assert (
        client.patch(
            f"/api/v1/accounts/{admin_id}/status",
            headers=headers,
            json={"is_active": False},
        ).status_code
        == 409
    )
    assert (
        client.patch(
            f"/api/v1/accounts/{admin_id}",
            headers=headers,
            json={"role": "TEACHER"},
        ).status_code
        == 409
    )

    with database_session(isolated_connection) as db:
        admin = db.get(User, admin_id)
        assert admin is not None
        with pytest.raises(HTTPException) as caught:
            _protect_admin_invariant(
                db,
                admin,
                removing_active_admin=True,
            )
        assert caught.value.status_code == 409


def test_admin_password_reset_revokes_old_token_and_redacts_audit(
    isolated_connection: Connection,
):
    created = create_account(
        isolated_connection,
        username="reset.student",
        role=Role.STUDENT.value,
        password="ResetBefore!2026",
    )
    old_token = login("reset.student", "ResetBefore!2026")
    reset = client.patch(
        f"/api/v1/accounts/{created['id']}/password",
        headers=admin_auth(),
        json={
            "new_password": "ResetAfter!2026",
            "confirm_password": "ResetAfter!2026",
        },
    )
    assert reset.status_code == 200
    assert_no_secret_fields(reset.json())

    revoked = client.get(
        "/api/v1/profile",
        headers={"Authorization": f"Bearer {old_token}"},
    )
    assert revoked.status_code == 401
    assert login("reset.student", "ResetAfter!2026")

    audit_response = client.get(
        "/api/v1/accounts/audit-logs",
        headers=admin_auth(),
        params={"target_user_id": created["id"]},
    )
    assert audit_response.status_code == 200
    audit_body = audit_response.json()
    assert any(row["action"] == "PASSWORD_RESET" for row in audit_body)
    assert_no_secret_fields(audit_body)
    serialized = json.dumps(audit_body)
    assert "ResetBefore!2026" not in serialized
    assert "ResetAfter!2026" not in serialized
    assert "password_hash" not in serialized


def test_admin_lock_unlock_and_soft_delete_revoke_sessions(
    isolated_connection: Connection,
):
    created = create_account(
        isolated_connection,
        username="lifecycle.student",
        role=Role.STUDENT.value,
        password="Lifecycle!2026",
    )
    old_token = login("lifecycle.student", "Lifecycle!2026")
    locked = client.patch(
        f"/api/v1/accounts/{created['id']}/status",
        headers=admin_auth(),
        json={"is_active": False},
    )
    assert locked.status_code == 200
    assert locked.json()["status"] == "LOCKED"
    assert (
        client.get(
            "/api/v1/profile",
            headers={"Authorization": f"Bearer {old_token}"},
        ).status_code
        == 401
    )

    unlocked = client.patch(
        f"/api/v1/accounts/{created['id']}/status",
        headers=admin_auth(),
        json={"is_active": True},
    )
    assert unlocked.status_code == 200
    active_token = login("lifecycle.student", "Lifecycle!2026")

    deleted = client.delete(
        f"/api/v1/accounts/{created['id']}",
        headers=admin_auth(),
    )
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "DELETED"
    assert deleted.json()["deleted_at"] is not None
    assert (
        client.get(
            "/api/v1/profile",
            headers={"Authorization": f"Bearer {active_token}"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={
                "username": "lifecycle.student",
                "password": "Lifecycle!2026",
            },
        ).status_code
        == 401
    )


def test_teacher_updates_own_profile_changes_password_and_cannot_escalate(
    isolated_connection: Connection,
):
    teacher_token = login("teacher01", TEACHER_PASSWORD)
    headers = {"Authorization": f"Bearer {teacher_token}"}

    profile = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={
            "full_name": "Cô Giáo Đã Sửa",
            "email": "teacher.updated@example.test",
        },
    )
    assert profile.status_code == 200
    assert profile.json()["email"] == "teacher.updated@example.test"
    assert_no_secret_fields(profile.json())

    mass_assignment = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"role": "ADMIN", "is_active": False},
    )
    assert mass_assignment.status_code == 422

    wrong_current = client.patch(
        "/api/v1/profile/password",
        headers=headers,
        json={
            "current_password": "WrongPassword!2026",
            "new_password": NEW_PASSWORD,
            "confirm_password": NEW_PASSWORD,
        },
    )
    assert wrong_current.status_code == 400

    changed = client.patch(
        "/api/v1/profile/password",
        headers=headers,
        json={
            "current_password": TEACHER_PASSWORD,
            "new_password": NEW_PASSWORD,
            "confirm_password": NEW_PASSWORD,
        },
    )
    assert changed.status_code == 200
    assert changed.json()["reauthentication_required"] is True
    assert (
        client.get("/api/v1/profile", headers=headers).status_code == 401
    )
    assert login("teacher01", NEW_PASSWORD)


def test_student_profile_is_read_only_and_management_apis_are_forbidden(
    isolated_connection: Connection,
):
    headers = auth("student01", STUDENT_PASSWORD)
    student_id = account_id(isolated_connection, "student01")

    profile = client.get("/api/v1/profile", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["role"] == "STUDENT"
    assert_no_secret_fields(profile.json())

    forbidden_requests = [
        client.patch(
            "/api/v1/profile",
            headers=headers,
            json={"full_name": "Không Được Sửa"},
        ),
        client.patch(
            "/api/v1/profile/password",
            headers=headers,
            json={
                "current_password": STUDENT_PASSWORD,
                "new_password": NEW_PASSWORD,
                "confirm_password": NEW_PASSWORD,
            },
        ),
        client.get("/api/v1/accounts", headers=headers),
        client.get(
            f"/api/v1/accounts/{student_id}",
            headers=headers,
        ),
        client.get("/api/v1/accounts/audit-logs", headers=headers),
        client.get("/api/v1/teachers/me/students", headers=headers),
        client.post(
            "/api/v1/accounts",
            headers=headers,
            json={},
        ),
    ]
    assert all(response.status_code == 403 for response in forbidden_requests)


def test_teacher_scope_blocks_idor_and_mass_assignment(
    isolated_connection: Connection,
):
    second_teacher = create_account(
        isolated_connection,
        username="teacher02",
        role=Role.TEACHER.value,
        password="TeacherTwo!2026",
    )
    outside_student = create_account(
        isolated_connection,
        username="outside.student",
        role=Role.STUDENT.value,
        password="OutsideStudent!2026",
        managed_by_teacher_id=second_teacher["id"],
        class_name="Lớp 9B",
    )
    teacher_one_headers = auth("teacher01", TEACHER_PASSWORD)
    teacher_two_headers = auth("teacher02", "TeacherTwo!2026")

    first_scope = client.get(
        "/api/v1/teachers/me/students",
        headers=teacher_one_headers,
    )
    assert first_scope.status_code == 200
    assert "outside.student" not in {
        item["username"] for item in first_scope.json()["items"]
    }
    second_scope = client.get(
        "/api/v1/teachers/me/students",
        headers=teacher_two_headers,
    )
    assert second_scope.status_code == 200
    assert {
        item["username"] for item in second_scope.json()["items"]
    } == {"outside.student"}

    outside_id = outside_student["id"]
    idor_responses = [
        client.get(
            f"/api/v1/teachers/me/students/{outside_id}",
            headers=teacher_one_headers,
        ),
        client.patch(
            f"/api/v1/teachers/me/students/{outside_id}",
            headers=teacher_one_headers,
            json={"full_name": "Chiếm Quyền"},
        ),
        client.patch(
            f"/api/v1/teachers/me/students/{outside_id}/password",
            headers=teacher_one_headers,
            json={
                "new_password": NEW_PASSWORD,
                "confirm_password": NEW_PASSWORD,
            },
        ),
        client.patch(
            f"/api/v1/teachers/me/students/{outside_id}/status",
            headers=teacher_one_headers,
            json={"is_active": False},
        ),
    ]
    assert all(response.status_code == 404 for response in idor_responses)

    own_student_id = account_id(isolated_connection, "student01")
    mass_assignment = client.patch(
        f"/api/v1/teachers/me/students/{own_student_id}",
        headers=teacher_one_headers,
        json={
            "role": "ADMIN",
            "is_active": False,
            "teacher_id": second_teacher["id"],
            "class_id": 999,
        },
    )
    assert mass_assignment.status_code == 422
    generic_admin_requests = [
        client.get("/api/v1/accounts", headers=teacher_one_headers),
        client.get(
            f"/api/v1/accounts/{own_student_id}",
            headers=teacher_one_headers,
        ),
        client.post(
            "/api/v1/accounts",
            headers=teacher_one_headers,
            json={},
        ),
        client.patch(
            f"/api/v1/accounts/{own_student_id}",
            headers=teacher_one_headers,
            json={"full_name": "Không qua API Admin"},
        ),
        client.patch(
            f"/api/v1/accounts/{own_student_id}/password",
            headers=teacher_one_headers,
            json={
                "new_password": NEW_PASSWORD,
                "confirm_password": NEW_PASSWORD,
            },
        ),
        client.patch(
            f"/api/v1/accounts/{own_student_id}/status",
            headers=teacher_one_headers,
            json={"is_active": False},
        ),
        client.delete(
            f"/api/v1/accounts/{own_student_id}",
            headers=teacher_one_headers,
        ),
        client.get(
            "/api/v1/accounts/audit-logs",
            headers=teacher_one_headers,
        ),
    ]
    assert all(response.status_code == 403 for response in generic_admin_requests)


def test_teacher_can_manage_only_assigned_student_lifecycle(
    isolated_connection: Connection,
):
    teacher_id = account_id(isolated_connection, "teacher01")
    student = create_account(
        isolated_connection,
        username="managed.student",
        role=Role.STUDENT.value,
        password="ManagedBefore!2026",
        managed_by_teacher_id=teacher_id,
        class_name="Lớp 7A",
    )
    teacher_headers = auth("teacher01", TEACHER_PASSWORD)
    old_student_token = login("managed.student", "ManagedBefore!2026")

    updated = client.patch(
        f"/api/v1/teachers/me/students/{student['id']}",
        headers=teacher_headers,
        json={
            "full_name": "Học Sinh Được Quản Lý",
            "email": "managed.updated@example.test",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Học Sinh Được Quản Lý"

    reset = client.patch(
        f"/api/v1/teachers/me/students/{student['id']}/password",
        headers=teacher_headers,
        json={
            "new_password": "ManagedAfter!2026",
            "confirm_password": "ManagedAfter!2026",
        },
    )
    assert reset.status_code == 200
    assert (
        client.get(
            "/api/v1/profile",
            headers={"Authorization": f"Bearer {old_student_token}"},
        ).status_code
        == 401
    )

    locked = client.patch(
        f"/api/v1/teachers/me/students/{student['id']}/status",
        headers=teacher_headers,
        json={"is_active": False},
    )
    assert locked.status_code == 200
    assert locked.json()["status"] == "LOCKED"
    assert (
        client.post(
            "/api/v1/auth/login",
            json={
                "username": "managed.student",
                "password": "ManagedAfter!2026",
            },
        ).status_code
        == 401
    )

    unlocked = client.patch(
        f"/api/v1/teachers/me/students/{student['id']}/status",
        headers=teacher_headers,
        json={"is_active": True},
    )
    assert unlocked.status_code == 200
    assert login("managed.student", "ManagedAfter!2026")


def test_missing_invalid_and_expired_tokens_return_401(
    isolated_connection: Connection,
):
    assert client.get("/api/v1/accounts").status_code == 401
    assert (
        client.get(
            "/api/v1/accounts",
            headers={"Authorization": "Bearer not-a-jwt"},
        ).status_code
        == 401
    )

    admin_id = account_id(isolated_connection, "admin01")
    expired = jwt.encode(
        {
            "sub": str(admin_id),
            "role": "ADMIN",
            "ver": 0,
            "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
        },
        JWT_SECRET,
        algorithm="HS256",
    )
    assert (
        client.get(
            "/api/v1/accounts",
            headers={"Authorization": f"Bearer {expired}"},
        ).status_code
        == 401
    )
    legacy_without_version = jwt.encode(
        {
            "sub": str(admin_id),
            "role": "ADMIN",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        JWT_SECRET,
        algorithm="HS256",
    )
    assert (
        client.get(
            "/api/v1/accounts",
            headers={"Authorization": f"Bearer {legacy_without_version}"},
        ).status_code
        == 401
    )


def test_teacher_submission_queries_and_grading_are_scope_constrained(
    isolated_connection: Connection,
):
    second_teacher = create_account(
        isolated_connection,
        username="grading.teacher",
        role=Role.TEACHER.value,
        password="GradingTeacher!2026",
    )
    outside_student = create_account(
        isolated_connection,
        username="grading.student",
        role=Role.STUDENT.value,
        password="GradingStudent!2026",
        managed_by_teacher_id=second_teacher["id"],
        class_name="Lớp Chấm Riêng",
    )

    with database_session(isolated_connection) as db:
        homework = db.scalar(
            select(Exercise)
            .where(Exercise.exercise_type == ExerciseType.HOMEWORK.value)
            .order_by(Exercise.id)
        )
        assert homework is not None
        submission = Submission(
            exercise_id=homework.id,
            student_id=outside_student["id"],
            source_code="print('scope')",
            status=SubmissionStatus.SUBMITTED.value,
            is_grade_locked=False,
        )
        db.add(submission)
        db.commit()
        submission_id = submission.id

    teacher_one_headers = auth("teacher01", TEACHER_PASSWORD)
    teacher_two_headers = auth("grading.teacher", "GradingTeacher!2026")
    first_list = client.get(
        "/api/v1/teacher/submissions",
        headers=teacher_one_headers,
    )
    assert first_list.status_code == 200
    assert submission_id not in {row["id"] for row in first_list.json()}

    second_list = client.get(
        "/api/v1/teacher/submissions",
        headers=teacher_two_headers,
    )
    assert second_list.status_code == 200
    assert submission_id in {row["id"] for row in second_list.json()}

    idor_grade = client.patch(
        f"/api/v1/teacher/submissions/{submission_id}/grade",
        headers=teacher_one_headers,
        json={
            "score": 8,
            "teacher_comment": "Không được phép",
            "lock_grade": False,
        },
    )
    assert idor_grade.status_code == 404

    own_grade = client.patch(
        f"/api/v1/teacher/submissions/{submission_id}/grade",
        headers=teacher_two_headers,
        json={
            "score": 8,
            "teacher_comment": "Đúng phạm vi",
            "lock_grade": True,
        },
    )
    assert own_grade.status_code == 200
    assert own_grade.json()["score"] == 8


def test_account_and_audit_responses_never_expose_password_hash(
    isolated_connection: Connection,
):
    created = create_account(
        isolated_connection,
        username="redaction.student",
        role=Role.STUDENT.value,
        password="Redaction!2026",
    )
    detail = client.get(
        f"/api/v1/accounts/{created['id']}",
        headers=admin_auth(),
    )
    assert detail.status_code == 200
    assert_no_secret_fields(detail.json())

    logs = client.get(
        "/api/v1/accounts/audit-logs",
        headers=admin_auth(),
        params={"target_user_id": created["id"]},
    )
    assert logs.status_code == 200
    assert_no_secret_fields(logs.json())
    serialized = json.dumps(logs.json())
    assert "Redaction!2026" not in serialized
    assert "password_hash" not in serialized

    with database_session(isolated_connection) as db:
        audit_rows = db.scalars(
            select(AccountAuditLog).where(
                AccountAuditLog.target_user_id == created["id"]
            )
        ).all()
        assert audit_rows
        for row in audit_rows:
            raw = f"{row.before_data or ''}{row.after_data or ''}"
            assert "Redaction!2026" not in raw
            assert "password_hash" not in raw
