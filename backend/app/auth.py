"""Authentication primitives shared by course and account-management APIs."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .authorization import Permission, has_permission
from .database import SessionLocal
from .models import Role, User


JWT_SECRET = os.getenv("JWT_SECRET_KEY", "development-only-change-me")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
bearer = HTTPBearer(auto_error=False)


def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DB = Annotated[Session, Depends(db_session)]


def is_strong_password(value: str) -> bool:
    encoded_length = len(value.encode("utf-8"))
    return (
        len(value) >= 12
        and encoded_length <= 72
        and any(char.islower() for char in value)
        and any(char.isupper() for char in value)
        and any(char.isdigit() for char in value)
        and any(not char.isalnum() for char in value)
        and not value.lower().startswith(("set-", "replace-", "change-"))
    )


def hash_password(value: str) -> str:
    return bcrypt.hashpw(value.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(value: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            value.encode("utf-8"), password_hash.encode("ascii")
        )
    except (UnicodeError, ValueError):
        return False


def token_for(user: User) -> str:
    return jwt.encode(
        {
            "sub": str(user.id),
            "role": user.role,
            "ver": user.token_version,
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        },
        JWT_SECRET,
        algorithm="HS256",
    )


def current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer)
    ],
    db: DB,
) -> User:
    if credentials is None:
        raise HTTPException(
            401,
            "Bạn cần đăng nhập để tiếp tục.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=["HS256"],
        )
        user_id = int(payload["sub"])
        token_version = int(payload["ver"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            401,
            "Phiên đăng nhập không hợp lệ hoặc đã hết hạn.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    user = db.get(User, user_id)
    if (
        not user
        or not user.is_active
        or user.deleted_at is not None
        or token_version != user.token_version
        or user.role not in {role.value for role in Role}
    ):
        raise HTTPException(
            401,
            "Tài khoản hoặc phiên đăng nhập không khả dụng.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require(role: Role):
    def check(user: Annotated[User, Depends(current_user)]) -> User:
        if user.role != role.value:
            raise HTTPException(403, "Bạn không có quyền truy cập khu vực này.")
        return user

    return check


def require_permission(permission: Permission):
    def check(user: Annotated[User, Depends(current_user)]) -> User:
        if not has_permission(user, permission):
            raise HTTPException(403, "Bạn không có quyền thực hiện thao tác này.")
        return user

    return check


Student = Annotated[User, Depends(require(Role.STUDENT))]
Teacher = Annotated[User, Depends(require(Role.TEACHER))]
Admin = Annotated[User, Depends(require(Role.ADMIN))]
