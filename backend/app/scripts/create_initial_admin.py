"""Create the first Admin without embedding credentials in source or shell history.

Run after ``alembic upgrade head``:

    python -m app.scripts.create_initial_admin

Values are read from ``INITIAL_ADMIN_*`` environment variables.  When running
interactively, missing non-secret values are prompted and the password is read
with ``getpass`` so it is never echoed.
"""

from __future__ import annotations

from getpass import getpass
import os
import sys

from app.account_management import create_initial_admin
from app.auth import is_strong_password
from app.main import SessionLocal, verify_database_ready


PASSWORD_POLICY = (
    "Mật khẩu phải có ít nhất 12 ký tự, không quá 72 byte, gồm chữ hoa, "
    "chữ thường, số và ký tự đặc biệt; không dùng tiền tố "
    "set-, replace- hoặc change-."
)


def _value(name: str, label: str, *, optional: bool = False) -> str:
    value = os.getenv(name, "").strip()
    if value:
        return value
    if sys.stdin.isatty():
        value = input(f"{label}: ").strip()
    if not value and not optional:
        raise RuntimeError(f"Thiếu biến môi trường {name}.")
    return value


def _password() -> str:
    password = os.getenv("INITIAL_ADMIN_PASSWORD", "")
    if password:
        if not is_strong_password(password):
            raise RuntimeError(
                f"INITIAL_ADMIN_PASSWORD chưa đạt yêu cầu. {PASSWORD_POLICY}"
            )
        return password
    if not sys.stdin.isatty():
        raise RuntimeError("Thiếu biến môi trường INITIAL_ADMIN_PASSWORD.")

    print(PASSWORD_POLICY)
    while True:
        password = getpass("Mật khẩu Admin: ")
        confirmation = getpass("Nhập lại mật khẩu Admin: ")
        if password != confirmation:
            print("Xác nhận mật khẩu không khớp. Vui lòng nhập lại.")
            continue
        if not is_strong_password(password):
            print(f"Mật khẩu chưa đạt yêu cầu. {PASSWORD_POLICY}")
            continue
        return password


def main() -> None:
    verify_database_ready()
    username = _value("INITIAL_ADMIN_USERNAME", "Tên đăng nhập Admin")
    full_name = _value("INITIAL_ADMIN_FULL_NAME", "Họ tên Admin")
    email = _value("INITIAL_ADMIN_EMAIL", "Email Admin (có thể bỏ trống)", optional=True)
    password = _password()

    with SessionLocal() as db:
        admin = create_initial_admin(
            db,
            username=username,
            full_name=full_name,
            email=email or None,
            password=password,
        )
        print(f"Đã tạo Admin đầu tiên: id={admin.id}, username={admin.username}")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        raise SystemExit(f"Lỗi: {exc}") from None
