"""Account-management API with field-level DTOs and resource-scope checks."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
import json
import re
from typing import Annotated, Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import (
    DB,
    Teacher,
    current_user,
    hash_password,
    is_strong_password,
    require_permission,
    verify_password,
)
from .authorization import Permission, teacher_manages_student
from .models import AccountAuditLog, Role, TeacherStudentAssignment, User, utc_now


router = APIRouter(prefix="/api/v1", tags=["account-management"])
USERNAME_PATTERN = re.compile(r"^[a-z0-9_.-]{3,40}$")
PHONE_PATTERN = re.compile(r"^[0-9+(). -]{7,30}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
AUDIT_FIELDS = {
    "id",
    "username",
    "full_name",
    "email",
    "phone",
    "avatar_url",
    "role",
    "status",
    "is_active",
    "must_change_password",
    "managed_by_teacher_id",
    "managed_by_teacher_name",
    "class_name",
    "deleted_at",
    "token_version",
}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AccountStatus(str, Enum):
    ACTIVE = "ACTIVE"
    LOCKED = "LOCKED"
    DELETED = "DELETED"


def _normalize_username(value: Optional[str]) -> str:
    if value is None:
        raise ValueError("Tên đăng nhập không được để trống.")
    cleaned = value.strip().lower()
    if not USERNAME_PATTERN.fullmatch(cleaned):
        raise ValueError(
            "Tên đăng nhập cần 3–40 ký tự: chữ thường, số, dấu chấm, gạch ngang hoặc gạch dưới."
        )
    return cleaned


def _normalize_full_name(value: Optional[str]) -> str:
    if value is None:
        raise ValueError("Họ tên không được để trống.")
    cleaned = " ".join(value.split())
    if len(cleaned) < 2:
        raise ValueError("Họ tên phải có ít nhất 2 ký tự.")
    return cleaned


def _normalize_email(value: Optional[str]) -> Optional[str]:
    if value is None or not value.strip():
        return None
    cleaned = value.strip().lower()
    if len(cleaned) > 120 or not EMAIL_PATTERN.fullmatch(cleaned):
        raise ValueError("Email không đúng định dạng.")
    return cleaned


def _normalize_phone(value: Optional[str]) -> Optional[str]:
    if value is None or not value.strip():
        return None
    cleaned = value.strip()
    if not PHONE_PATTERN.fullmatch(cleaned):
        raise ValueError("Số điện thoại không đúng định dạng.")
    return cleaned


def _normalize_avatar(value: Optional[str]) -> Optional[str]:
    if value is None or not value.strip():
        return None
    cleaned = value.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme != "https" or not parsed.hostname or len(cleaned) > 500:
        raise ValueError("Ảnh đại diện phải là URL HTTPS hợp lệ.")
    return cleaned


def _normalize_class_name(value: Optional[str]) -> Optional[str]:
    if value is None or not value.strip():
        return None
    cleaned = " ".join(value.split())
    if len(cleaned) > 80:
        raise ValueError("Tên lớp không được vượt quá 80 ký tự.")
    return cleaned


def _validate_new_password(value: str) -> str:
    if not is_strong_password(value):
        raise ValueError(
            "Mật khẩu phải dài 12–72 byte và có chữ hoa, chữ thường, số, ký tự đặc biệt."
        )
    return value


class AccountOut(BaseModel):
    id: int
    username: str
    full_name: str
    email: Optional[str]
    phone: Optional[str]
    avatar_url: Optional[str]
    role: str
    status: str
    is_active: bool
    must_change_password: bool
    managed_by_teacher_id: Optional[int]
    managed_by_teacher_name: Optional[str]
    class_name: Optional[str]
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]
    last_password_changed_at: Optional[datetime]


class AccountListOut(BaseModel):
    items: list[AccountOut]
    total: int
    limit: int
    offset: int


class AuditLogOut(BaseModel):
    id: int
    actor_user_id: Optional[int]
    target_user_id: Optional[int]
    action: str
    before: Optional[dict]
    after: Optional[dict]
    ip_address: Optional[str]
    request_id: Optional[str]
    created_at: datetime


class AdminAccountCreateIn(StrictModel):
    username: str
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    role: Role
    password: str = Field(min_length=12, max_length=200)
    confirm_password: str = Field(min_length=12, max_length=200)
    managed_by_teacher_id: Optional[int] = None
    class_name: Optional[str] = None
    is_active: bool = True

    _username = field_validator("username")(_normalize_username)
    _full_name = field_validator("full_name")(_normalize_full_name)
    _email = field_validator("email")(_normalize_email)
    _phone = field_validator("phone")(_normalize_phone)
    _avatar = field_validator("avatar_url")(_normalize_avatar)
    _class_name = field_validator("class_name")(_normalize_class_name)
    _password = field_validator("password")(_validate_new_password)

    @model_validator(mode="after")
    def validate_create(self):
        if self.password != self.confirm_password:
            raise ValueError("Xác nhận mật khẩu không khớp.")
        if self.role != Role.STUDENT and (
            self.managed_by_teacher_id is not None or self.class_name is not None
        ):
            raise ValueError("Chỉ tài khoản học sinh mới được gán giáo viên/lớp.")
        if self.class_name and self.managed_by_teacher_id is None:
            raise ValueError("Phải chọn giáo viên trước khi gán lớp.")
        return self


class AdminAccountPatchIn(StrictModel):
    username: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    role: Optional[Role] = None
    managed_by_teacher_id: Optional[int] = None
    class_name: Optional[str] = None

    _username = field_validator("username")(_normalize_username)
    _full_name = field_validator("full_name")(_normalize_full_name)
    _email = field_validator("email")(_normalize_email)
    _phone = field_validator("phone")(_normalize_phone)
    _avatar = field_validator("avatar_url")(_normalize_avatar)
    _class_name = field_validator("class_name")(_normalize_class_name)

    @field_validator("role")
    @classmethod
    def role_cannot_be_null(cls, value: Optional[Role]) -> Role:
        if value is None:
            raise ValueError("Vai trò không được để trống.")
        return value


class ProfilePatchIn(StrictModel):
    username: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None

    _username = field_validator("username")(_normalize_username)
    _full_name = field_validator("full_name")(_normalize_full_name)
    _email = field_validator("email")(_normalize_email)
    _phone = field_validator("phone")(_normalize_phone)
    _avatar = field_validator("avatar_url")(_normalize_avatar)


class ManagedStudentPatchIn(StrictModel):
    username: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None

    _username = field_validator("username")(_normalize_username)
    _full_name = field_validator("full_name")(_normalize_full_name)
    _email = field_validator("email")(_normalize_email)
    _phone = field_validator("phone")(_normalize_phone)
    _avatar = field_validator("avatar_url")(_normalize_avatar)


class ChangeOwnPasswordIn(StrictModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=12, max_length=200)
    confirm_password: str = Field(min_length=12, max_length=200)

    _password = field_validator("new_password")(_validate_new_password)

    @model_validator(mode="after")
    def validate_confirmation(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Xác nhận mật khẩu không khớp.")
        if self.new_password == self.current_password:
            raise ValueError("Mật khẩu mới phải khác mật khẩu hiện tại.")
        return self


class ResetPasswordIn(StrictModel):
    new_password: str = Field(min_length=12, max_length=200)
    confirm_password: str = Field(min_length=12, max_length=200)

    _password = field_validator("new_password")(_validate_new_password)

    @model_validator(mode="after")
    def validate_confirmation(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Xác nhận mật khẩu không khớp.")
        return self


class AccountStatusIn(StrictModel):
    is_active: bool


AccountLister = Annotated[
    User, Depends(require_permission(Permission.ACCOUNT_LIST))
]
AccountCreator = Annotated[
    User, Depends(require_permission(Permission.ACCOUNT_CREATE))
]
AccountUpdater = Annotated[
    User, Depends(require_permission(Permission.ACCOUNT_UPDATE_ANY))
]
AccountDeleter = Annotated[
    User, Depends(require_permission(Permission.ACCOUNT_DELETE))
]
AccountPasswordResetter = Annotated[
    User, Depends(require_permission(Permission.ACCOUNT_RESET_PASSWORD))
]
SelfUpdater = Annotated[
    User, Depends(require_permission(Permission.ACCOUNT_UPDATE_SELF))
]
AuditViewer = Annotated[
    User, Depends(require_permission(Permission.AUDIT_LOG_VIEW))
]


def _assignment_for(
    db: Session, student_id: int
) -> Optional[TeacherStudentAssignment]:
    with db.no_autoflush:
        return db.scalar(
            select(TeacherStudentAssignment).where(
                TeacherStudentAssignment.student_id == student_id
            )
        )


def _account_dict(db: Session, user: User) -> dict:
    with db.no_autoflush:
        assignment = (
            _assignment_for(db, user.id)
            if user.role == Role.STUDENT.value
            else None
        )
        teacher = db.get(User, assignment.teacher_id) if assignment else None
    status = (
        AccountStatus.DELETED.value
        if user.deleted_at is not None
        else AccountStatus.ACTIVE.value
        if user.is_active
        else AccountStatus.LOCKED.value
    )
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "avatar_url": user.avatar_url,
        "role": user.role,
        "status": status,
        "is_active": user.is_active,
        "must_change_password": user.must_change_password,
        "managed_by_teacher_id": assignment.teacher_id if assignment else None,
        "managed_by_teacher_name": teacher.full_name if teacher else None,
        "class_name": assignment.class_name if assignment else None,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
        "deleted_at": user.deleted_at,
        "last_password_changed_at": user.last_password_changed_at,
        "token_version": user.token_version,
    }


def _safe_audit_snapshot(value: Optional[dict]) -> Optional[dict]:
    if value is None:
        return None
    return {key: value[key] for key in AUDIT_FIELDS if key in value}


def _audit(
    db: Session,
    actor: Optional[User],
    action: str,
    target: Optional[User],
    request: Optional[Request],
    before: Optional[dict] = None,
    after: Optional[dict] = None,
) -> None:
    db.add(
        AccountAuditLog(
            actor_user_id=actor.id if actor else None,
            target_user_id=target.id if target else None,
            action=action,
            before_data=json.dumps(
                _safe_audit_snapshot(before), ensure_ascii=False, default=str
            )
            if before is not None
            else None,
            after_data=json.dumps(
                _safe_audit_snapshot(after), ensure_ascii=False, default=str
            )
            if after is not None
            else None,
            ip_address=(
                request.client.host
                if request is not None and request.client
                else None
            ),
            request_id=(
                getattr(request.state, "request_id", None)
                if request is not None
                else None
            ),
        )
    )


def _ensure_unique_identity(
    db: Session,
    username: Optional[str],
    email: Optional[str],
    exclude_user_id: Optional[int] = None,
) -> None:
    if username is not None:
        query = select(User.id).where(func.lower(User.username) == username.lower())
        if exclude_user_id is not None:
            query = query.where(User.id != exclude_user_id)
        if db.scalar(query) is not None:
            raise HTTPException(409, "Tên đăng nhập đã được sử dụng.")
    if email is not None:
        query = select(User.id).where(func.lower(User.email) == email.lower())
        if exclude_user_id is not None:
            query = query.where(User.id != exclude_user_id)
        if db.scalar(query) is not None:
            raise HTTPException(409, "Email đã được sử dụng.")


def _teacher_or_422(db: Session, teacher_id: int) -> User:
    teacher = db.get(User, teacher_id)
    if (
        not teacher
        or teacher.role != Role.TEACHER.value
        or not teacher.is_active
        or teacher.deleted_at is not None
    ):
        raise HTTPException(422, "Giáo viên quản lý không hợp lệ.")
    return teacher


def _sync_assignment(
    db: Session,
    student: User,
    teacher_id: Optional[int],
    class_name: Optional[str],
    actor: User,
) -> None:
    assignment = _assignment_for(db, student.id)
    if student.role != Role.STUDENT.value:
        if assignment:
            db.delete(assignment)
        if teacher_id is not None or class_name is not None:
            raise HTTPException(
                422, "Chỉ tài khoản học sinh mới được gán giáo viên/lớp."
            )
        return
    if teacher_id is None:
        if class_name is not None:
            raise HTTPException(422, "Phải chọn giáo viên trước khi gán lớp.")
        if assignment:
            db.delete(assignment)
        return
    _teacher_or_422(db, teacher_id)
    if assignment is None:
        db.add(
            TeacherStudentAssignment(
                teacher_id=teacher_id,
                student_id=student.id,
                class_name=class_name,
                created_by=actor.id,
            )
        )
    else:
        assignment.teacher_id = teacher_id
        assignment.class_name = class_name
        assignment.updated_at = utc_now()


def _active_admins_for_update(db: Session) -> list[User]:
    return db.scalars(
        select(User)
        .where(
            User.role == Role.ADMIN.value,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
        .with_for_update()
    ).all()


def _protect_admin_invariant(
    db: Session,
    target: User,
    *,
    removing_active_admin: bool,
) -> None:
    if (
        removing_active_admin
        and target.role == Role.ADMIN.value
        and target.is_active
        and target.deleted_at is None
        and len(_active_admins_for_update(db)) <= 1
    ):
        raise HTTPException(409, "Không thể vô hiệu hóa tài khoản Admin cuối cùng.")


def _managed_student_or_404(
    db: Session, teacher: User, student_id: int
) -> tuple[User, TeacherStudentAssignment]:
    row = db.execute(
        select(User, TeacherStudentAssignment)
        .join(
            TeacherStudentAssignment,
            TeacherStudentAssignment.student_id == User.id,
        )
        .where(
            User.id == student_id,
            User.role == Role.STUDENT.value,
            User.deleted_at.is_(None),
            TeacherStudentAssignment.teacher_id == teacher.id,
        )
    ).first()
    if not row:
        raise HTTPException(404, "Không tìm thấy học sinh trong phạm vi quản lý.")
    student, assignment = row
    if not teacher_manages_student(teacher, student, assignment):
        raise HTTPException(404, "Không tìm thấy học sinh trong phạm vi quản lý.")
    return student, assignment


def _commit_account_change(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            409, "Tên đăng nhập, email hoặc quan hệ tài khoản đã tồn tại."
        ) from exc


def _flush_account_change(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            409, "Tên đăng nhập, email hoặc quan hệ tài khoản đã tồn tại."
        ) from exc


def create_initial_admin(
    db: Session,
    *,
    username: str,
    full_name: str,
    password: str,
    email: Optional[str] = None,
) -> User:
    """Create exactly one first Admin without promoting an existing user."""
    if db.scalar(select(User.id).where(User.role == Role.ADMIN.value)) is not None:
        raise RuntimeError("Hệ thống đã có tài khoản Admin; không bootstrap lại.")
    clean_username = _normalize_username(username)
    clean_name = _normalize_full_name(full_name)
    clean_email = _normalize_email(email)
    if not is_strong_password(password):
        raise RuntimeError(
            "INITIAL_ADMIN_PASSWORD phải dài 12–72 byte và đủ độ phức tạp."
        )
    _ensure_unique_identity(db, clean_username, clean_email)
    admin = User(
        username=clean_username,
        full_name=clean_name,
        email=clean_email,
        role=Role.ADMIN.value,
        password_hash=hash_password(password),
        is_active=True,
        must_change_password=False,
        last_password_changed_at=utc_now(),
    )
    db.add(admin)
    _flush_account_change(db)
    _audit(
        db,
        actor=None,
        action="INITIAL_ADMIN_CREATED",
        target=admin,
        request=None,
        after=_account_dict(db, admin),
    )
    _commit_account_change(db)
    db.refresh(admin)
    return admin


@router.get("/profile", response_model=AccountOut)
def get_profile(db: DB, user: Annotated[User, Depends(current_user)]):
    return _account_dict(db, user)


@router.patch("/profile", response_model=AccountOut)
def update_profile(
    data: ProfilePatchIn,
    request: Request,
    db: DB,
    user: SelfUpdater,
):
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(400, "Không có dữ liệu cần cập nhật.")
    _ensure_unique_identity(
        db,
        changes.get("username"),
        changes.get("email"),
        exclude_user_id=user.id,
    )
    before = _account_dict(db, user)
    for field, value in changes.items():
        setattr(user, field, value)
    user.updated_at = utc_now()
    after = _account_dict(db, user)
    _audit(db, user, "PROFILE_UPDATED", user, request, before, after)
    _commit_account_change(db)
    db.refresh(user)
    return _account_dict(db, user)


@router.patch("/profile/password")
def change_own_password(
    data: ChangeOwnPasswordIn,
    request: Request,
    db: DB,
    user: SelfUpdater,
):
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Mật khẩu hiện tại không đúng.")
    before = {"id": user.id, "token_version": user.token_version}
    user.password_hash = hash_password(data.new_password)
    user.last_password_changed_at = utc_now()
    user.must_change_password = False
    user.token_version += 1
    user.updated_at = utc_now()
    _audit(
        db,
        user,
        "PASSWORD_CHANGED",
        user,
        request,
        before,
        {"id": user.id, "token_version": user.token_version},
    )
    _commit_account_change(db)
    return {
        "message": "Đổi mật khẩu thành công. Vui lòng đăng nhập lại.",
        "reauthentication_required": True,
    }


@router.get("/accounts/audit-logs", response_model=list[AuditLogOut])
def list_account_audit_logs(
    db: DB,
    user: AuditViewer,
    action: Optional[str] = Query(default=None, max_length=80),
    target_user_id: Optional[int] = Query(default=None, ge=1),
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = select(AccountAuditLog)
    if action:
        query = query.where(AccountAuditLog.action == action)
    if target_user_id:
        query = query.where(AccountAuditLog.target_user_id == target_user_id)
    rows = db.scalars(
        query.order_by(AccountAuditLog.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return [
        {
            "id": item.id,
            "actor_user_id": item.actor_user_id,
            "target_user_id": item.target_user_id,
            "action": item.action,
            "before": json.loads(item.before_data) if item.before_data else None,
            "after": json.loads(item.after_data) if item.after_data else None,
            "ip_address": item.ip_address,
            "request_id": item.request_id,
            "created_at": item.created_at,
        }
        for item in rows
    ]


@router.get("/accounts", response_model=AccountListOut)
def list_accounts(
    db: DB,
    user: AccountLister,
    q: Optional[str] = Query(default=None, max_length=100),
    role: Optional[Role] = None,
    class_name: Optional[str] = Query(default=None, max_length=80),
    status: Optional[AccountStatus] = None,
    managed_by_teacher_id: Optional[int] = Query(default=None, ge=1),
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = select(User).outerjoin(
        TeacherStudentAssignment,
        TeacherStudentAssignment.student_id == User.id,
    )
    if q:
        term = f"%{q.strip()}%"
        query = query.where(
            or_(
                User.username.ilike(term),
                User.full_name.ilike(term),
            )
        )
    if role:
        query = query.where(User.role == role.value)
    if class_name:
        query = query.where(TeacherStudentAssignment.class_name.ilike(f"%{class_name}%"))
    if managed_by_teacher_id:
        query = query.where(
            TeacherStudentAssignment.teacher_id == managed_by_teacher_id
        )
    if status == AccountStatus.ACTIVE:
        query = query.where(User.is_active.is_(True), User.deleted_at.is_(None))
    elif status == AccountStatus.LOCKED:
        query = query.where(User.is_active.is_(False), User.deleted_at.is_(None))
    elif status == AccountStatus.DELETED:
        query = query.where(User.deleted_at.is_not(None))
    else:
        query = query.where(User.deleted_at.is_(None))
    query = query.distinct()
    total = db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    ) or 0
    items = db.scalars(
        query.order_by(User.created_at.desc(), User.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return {
        "items": [_account_dict(db, item) for item in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/accounts", response_model=AccountOut, status_code=201)
def create_account(
    data: AdminAccountCreateIn,
    request: Request,
    db: DB,
    user: AccountCreator,
):
    _ensure_unique_identity(db, data.username, data.email)
    account = User(
        username=data.username,
        full_name=data.full_name,
        email=data.email,
        phone=data.phone,
        avatar_url=data.avatar_url,
        role=data.role.value,
        password_hash=hash_password(data.password),
        is_active=data.is_active,
        must_change_password=data.role != Role.STUDENT,
        last_password_changed_at=utc_now(),
    )
    db.add(account)
    _flush_account_change(db)
    if data.role == Role.STUDENT:
        _sync_assignment(
            db,
            account,
            data.managed_by_teacher_id,
            data.class_name,
            user,
        )
        _flush_account_change(db)
    after = _account_dict(db, account)
    _audit(db, user, "ACCOUNT_CREATED", account, request, after=after)
    _commit_account_change(db)
    db.refresh(account)
    return _account_dict(db, account)


@router.get("/accounts/{account_id}", response_model=AccountOut)
def get_account(account_id: int, db: DB, user: AccountLister):
    account = db.get(User, account_id)
    if not account:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    return _account_dict(db, account)


@router.patch("/accounts/{account_id}", response_model=AccountOut)
def update_account(
    account_id: int,
    data: AdminAccountPatchIn,
    request: Request,
    db: DB,
    user: AccountUpdater,
):
    account = db.get(User, account_id)
    if not account or account.deleted_at is not None:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(400, "Không có dữ liệu cần cập nhật.")
    if account.id == user.id and "role" in changes:
        raise HTTPException(409, "Admin không được tự thay đổi vai trò của mình.")
    next_role = changes.get("role", Role(account.role))
    if (
        account.role == Role.TEACHER.value
        and next_role != Role.TEACHER
        and db.scalar(
            select(func.count(TeacherStudentAssignment.id)).where(
                TeacherStudentAssignment.teacher_id == account.id
            )
        )
    ):
        raise HTTPException(
            409,
            "Hãy chuyển toàn bộ học sinh sang giáo viên khác trước khi đổi vai trò.",
        )
    _protect_admin_invariant(
        db,
        account,
        removing_active_admin=(
            account.role == Role.ADMIN.value and next_role != Role.ADMIN
        ),
    )
    _ensure_unique_identity(
        db,
        changes.get("username"),
        changes.get("email"),
        exclude_user_id=account.id,
    )
    before = _account_dict(db, account)
    assignment_fields_present = {
        "managed_by_teacher_id",
        "class_name",
    } & changes.keys()
    teacher_id = changes.pop("managed_by_teacher_id", None)
    class_name = changes.pop("class_name", None)
    if "role" in changes:
        requested_role = changes["role"]
        if requested_role.value != account.role:
            account.token_version += 1
            account.must_change_password = requested_role != Role.STUDENT
        changes["role"] = requested_role.value
    for field, value in changes.items():
        setattr(account, field, value)
    account.updated_at = utc_now()
    if assignment_fields_present or account.role != Role.STUDENT.value:
        current_assignment = _assignment_for(db, account.id)
        if account.role != Role.STUDENT.value:
            resolved_teacher_id = None
            resolved_class_name = None
        else:
            resolved_teacher_id = (
                teacher_id
                if "managed_by_teacher_id" in assignment_fields_present
                else current_assignment.teacher_id
                if current_assignment
                else None
            )
            resolved_class_name = (
                None
                if (
                    "managed_by_teacher_id" in assignment_fields_present
                    and teacher_id is None
                )
                else class_name
                if "class_name" in assignment_fields_present
                else current_assignment.class_name
                if current_assignment
                else None
            )
        _sync_assignment(
            db,
            account,
            resolved_teacher_id,
            resolved_class_name,
            user,
        )
    _flush_account_change(db)
    after = _account_dict(db, account)
    action = (
        "ACCOUNT_ROLE_CHANGED"
        if before["role"] != after["role"]
        else "ACCOUNT_UPDATED"
    )
    _audit(db, user, action, account, request, before, after)
    _commit_account_change(db)
    db.refresh(account)
    return _account_dict(db, account)


@router.patch("/accounts/{account_id}/password")
def reset_account_password(
    account_id: int,
    data: ResetPasswordIn,
    request: Request,
    db: DB,
    user: AccountPasswordResetter,
):
    account = db.get(User, account_id)
    if not account or account.deleted_at is not None:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    if account.id == user.id:
        raise HTTPException(
            409,
            "Hãy dùng API đổi mật khẩu cá nhân và cung cấp mật khẩu hiện tại.",
        )
    before = {"id": account.id, "token_version": account.token_version}
    account.password_hash = hash_password(data.new_password)
    account.last_password_changed_at = utc_now()
    account.must_change_password = account.role != Role.STUDENT.value
    account.token_version += 1
    account.updated_at = utc_now()
    _audit(
        db,
        user,
        "PASSWORD_RESET",
        account,
        request,
        before,
        {
            "id": account.id,
            "token_version": account.token_version,
            "must_change_password": account.must_change_password,
        },
    )
    _commit_account_change(db)
    return {
        "message": "Đã đặt lại mật khẩu và thu hồi các phiên đăng nhập cũ.",
        "must_change_password": account.must_change_password,
    }


@router.patch("/accounts/{account_id}/status", response_model=AccountOut)
def update_account_status(
    account_id: int,
    data: AccountStatusIn,
    request: Request,
    db: DB,
    user: AccountUpdater,
):
    account = db.get(User, account_id)
    if not account or account.deleted_at is not None:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    if account.id == user.id and not data.is_active:
        raise HTTPException(409, "Admin không được tự khóa tài khoản đang dùng.")
    if account.is_active == data.is_active:
        raise HTTPException(400, "Tài khoản đã ở trạng thái được yêu cầu.")
    _protect_admin_invariant(
        db,
        account,
        removing_active_admin=not data.is_active,
    )
    before = _account_dict(db, account)
    account.is_active = data.is_active
    account.token_version += 1
    account.updated_at = utc_now()
    after = _account_dict(db, account)
    _audit(
        db,
        user,
        "ACCOUNT_UNLOCKED" if data.is_active else "ACCOUNT_LOCKED",
        account,
        request,
        before,
        after,
    )
    _commit_account_change(db)
    db.refresh(account)
    return _account_dict(db, account)


@router.delete("/accounts/{account_id}", response_model=AccountOut)
def delete_account(
    account_id: int,
    request: Request,
    db: DB,
    user: AccountDeleter,
):
    account = db.get(User, account_id)
    if not account or account.deleted_at is not None:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    if account.id == user.id:
        raise HTTPException(409, "Admin không được tự xóa tài khoản đang dùng.")
    if (
        account.role == Role.TEACHER.value
        and db.scalar(
            select(func.count(TeacherStudentAssignment.id)).where(
                TeacherStudentAssignment.teacher_id == account.id
            )
        )
    ):
        raise HTTPException(
            409,
            "Hãy chuyển toàn bộ học sinh sang giáo viên khác trước khi xóa.",
        )
    _protect_admin_invariant(db, account, removing_active_admin=True)
    before = _account_dict(db, account)
    if account.role == Role.STUDENT.value:
        assignment = _assignment_for(db, account.id)
        if assignment:
            db.delete(assignment)
    account.is_active = False
    account.deleted_at = utc_now()
    account.token_version += 1
    account.updated_at = utc_now()
    _flush_account_change(db)
    after = _account_dict(db, account)
    _audit(db, user, "ACCOUNT_SOFT_DELETED", account, request, before, after)
    _commit_account_change(db)
    db.refresh(account)
    return _account_dict(db, account)


@router.get("/teachers/me/students", response_model=AccountListOut)
def list_managed_students(
    db: DB,
    user: Teacher,
    q: Optional[str] = Query(default=None, max_length=100),
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = (
        select(User)
        .join(
            TeacherStudentAssignment,
            TeacherStudentAssignment.student_id == User.id,
        )
        .where(
            TeacherStudentAssignment.teacher_id == user.id,
            User.role == Role.STUDENT.value,
            User.deleted_at.is_(None),
        )
    )
    if q:
        term = f"%{q.strip()}%"
        query = query.where(
            or_(User.username.ilike(term), User.full_name.ilike(term))
        )
    total = db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    ) or 0
    students = db.scalars(
        query.order_by(User.full_name, User.id).offset(offset).limit(limit)
    ).all()
    return {
        "items": [_account_dict(db, item) for item in students],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/teachers/me/students/{student_id}", response_model=AccountOut)
def get_managed_student(
    student_id: int,
    db: DB,
    user: Teacher,
):
    student, _ = _managed_student_or_404(db, user, student_id)
    return _account_dict(db, student)


@router.patch("/teachers/me/students/{student_id}", response_model=AccountOut)
def update_managed_student(
    student_id: int,
    data: ManagedStudentPatchIn,
    request: Request,
    db: DB,
    user: Teacher,
):
    student, _ = _managed_student_or_404(db, user, student_id)
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(400, "Không có dữ liệu cần cập nhật.")
    _ensure_unique_identity(
        db,
        changes.get("username"),
        changes.get("email"),
        exclude_user_id=student.id,
    )
    before = _account_dict(db, student)
    for field, value in changes.items():
        setattr(student, field, value)
    student.updated_at = utc_now()
    after = _account_dict(db, student)
    _audit(db, user, "MANAGED_STUDENT_UPDATED", student, request, before, after)
    _commit_account_change(db)
    db.refresh(student)
    return _account_dict(db, student)


@router.patch("/teachers/me/students/{student_id}/password")
def reset_managed_student_password(
    student_id: int,
    data: ResetPasswordIn,
    request: Request,
    db: DB,
    user: Teacher,
):
    student, _ = _managed_student_or_404(db, user, student_id)
    before = {"id": student.id, "token_version": student.token_version}
    student.password_hash = hash_password(data.new_password)
    student.last_password_changed_at = utc_now()
    student.must_change_password = False
    student.token_version += 1
    student.updated_at = utc_now()
    _audit(
        db,
        user,
        "MANAGED_STUDENT_PASSWORD_RESET",
        student,
        request,
        before,
        {"id": student.id, "token_version": student.token_version},
    )
    _commit_account_change(db)
    return {
        "message": "Đã đặt lại mật khẩu học sinh và thu hồi phiên cũ.",
        "must_change_password": False,
    }


@router.patch("/teachers/me/students/{student_id}/status", response_model=AccountOut)
def update_managed_student_status(
    student_id: int,
    data: AccountStatusIn,
    request: Request,
    db: DB,
    user: Teacher,
):
    student, _ = _managed_student_or_404(db, user, student_id)
    if student.is_active == data.is_active:
        raise HTTPException(400, "Học sinh đã ở trạng thái được yêu cầu.")
    before = _account_dict(db, student)
    student.is_active = data.is_active
    student.token_version += 1
    student.updated_at = utc_now()
    after = _account_dict(db, student)
    _audit(
        db,
        user,
        "MANAGED_STUDENT_UNLOCKED"
        if data.is_active
        else "MANAGED_STUDENT_LOCKED",
        student,
        request,
        before,
        after,
    )
    _commit_account_change(db)
    db.refresh(student)
    return _account_dict(db, student)
