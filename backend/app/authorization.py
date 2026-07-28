"""Central role-to-permission mapping for account management.

Endpoint dependencies enforce coarse permissions.  Queries that target a
student must additionally constrain ``managed_by_teacher_id`` so possession of
an integer ID never grants access by itself.
"""

from __future__ import annotations

from enum import Enum

from sqlalchemy import Select, select

from .models import Role, TeacherStudentAssignment, User


class Permission(str, Enum):
    ACCOUNT_LIST = "account:list"
    ACCOUNT_VIEW = "account:view"
    ACCOUNT_CREATE = "account:create"
    ACCOUNT_UPDATE_ANY = "account:update:any"
    ACCOUNT_UPDATE_SELF = "account:update:self"
    ACCOUNT_UPDATE_MANAGED_STUDENT = "account:update:managed-student"
    ACCOUNT_DELETE = "account:delete"
    ACCOUNT_CHANGE_ROLE = "account:change-role"
    ACCOUNT_RESET_PASSWORD = "account:reset-password"
    ACCOUNT_RESET_MANAGED_STUDENT_PASSWORD = (
        "account:reset-managed-student-password"
    )
    ACCOUNT_LOCK = "account:lock"
    ACCOUNT_UNLOCK = "account:unlock"
    ACCOUNT_LOCK_MANAGED_STUDENT = "account:lock-managed-student"
    ACCOUNT_UNLOCK_MANAGED_STUDENT = "account:unlock-managed-student"
    AUDIT_LOG_VIEW = "audit-log:view"


ROLE_PERMISSIONS: dict[str, frozenset[Permission]] = {
    Role.ADMIN.value: frozenset(Permission),
    Role.TEACHER.value: frozenset(
        {
            Permission.ACCOUNT_UPDATE_SELF,
            Permission.ACCOUNT_UPDATE_MANAGED_STUDENT,
            Permission.ACCOUNT_RESET_MANAGED_STUDENT_PASSWORD,
            Permission.ACCOUNT_LOCK_MANAGED_STUDENT,
            Permission.ACCOUNT_UNLOCK_MANAGED_STUDENT,
        }
    ),
    Role.STUDENT.value: frozenset(),
}


def has_permission(user: User, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(user.role, frozenset())


def teacher_manages_student(
    teacher: User,
    student: User,
    assignment: TeacherStudentAssignment | None,
) -> bool:
    return (
        teacher.role == Role.TEACHER.value
        and student.role == Role.STUDENT.value
        and assignment is not None
        and assignment.teacher_id == teacher.id
        and assignment.student_id == student.id
        and student.deleted_at is None
    )


def managed_student_ids_query(teacher_id: int) -> Select:
    """Reusable data-scope predicate for every teacher-facing student query."""
    return (
        select(User.id)
        .join(
            TeacherStudentAssignment,
            TeacherStudentAssignment.student_id == User.id,
        )
        .where(
            TeacherStudentAssignment.teacher_id == teacher_id,
            User.role == Role.STUDENT.value,
            User.deleted_at.is_(None),
        )
    )
