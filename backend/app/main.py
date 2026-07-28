"""FastAPI application for the Python School learning platform."""

from __future__ import annotations

from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime
import json
import logging
import os
from threading import BoundedSemaphore, Lock
import time
from typing import Annotated, Optional
from urllib.parse import urlparse
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, func, inspect, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse

from .account_management import create_initial_admin, router as account_router
from .auth import (
    DB,
    JWT_SECRET,
    Student,
    Teacher,
    current_user,
    hash_password,
    is_strong_password,
    token_for,
    verify_password,
)
from .authorization import managed_student_ids_query
from .course_content import (
    COURSE,
    CONTENT_VERSION,
    PYTHON_VERSION,
    build_common_mistakes,
    build_examples,
    build_exercises,
    build_objectives,
    build_prerequisites,
    build_sources,
    build_theory,
)
from .database import (
    DATABASE_HOST,
    DATABASE_SSLMODE,
    IS_NEON_POOLER,
    IS_POSTGRES,
    IS_SQLITE,
    SessionLocal,
    engine,
)
from .models import (
    Base,
    ContentStatus,
    ExampleType,
    Exercise,
    ExerciseType,
    Lesson,
    LessonExample,
    LessonProgress,
    LessonSource,
    Level,
    PracticeAttempt,
    ProgressStatus,
    RetryPolicy,
    Role,
    SourceType,
    Submission,
    SubmissionStatus,
    TeacherStudentAssignment,
    User,
    utc_now,
)
from .sandbox import UnsafeCodeError, outputs_match, run_python, validate_source
from .source_checker import ALLOWED_SOURCE_DOMAINS, check_source_url


ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()
ALEMBIC_HEAD = "0003_account_management_rbac"
logger = logging.getLogger("uvicorn.error")

login_attempts: dict[str, deque[float]] = defaultdict(deque)
login_attempts_lock = Lock()
code_run_requests: dict[int, deque[float]] = defaultdict(deque)
code_run_requests_lock = Lock()
code_runner_enabled = os.getenv(
    "CODE_RUNNER_ENABLED", "true" if ENVIRONMENT != "production" else "false"
).lower() in {"1", "true", "yes"}
code_runner_slots = BoundedSemaphore(
    max(1, int(os.getenv("CODE_RUNNER_MAX_CONCURRENCY", "1")))
)


def _csv_env(name: str, fallback: str) -> list[str]:
    return list(
        dict.fromkeys(
            value.strip()
            for value in os.getenv(name, fallback).split(",")
            if value.strip()
        )
    )


def _normalize_origin(value: str) -> str:
    """Canonicalize a browser origin without accepting a URL path."""
    return value.rstrip("/")


def _is_https_origin(value: str) -> bool:
    try:
        parsed = urlparse(value)
        _ = parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme == "https"
        and parsed.hostname is not None
        and parsed.username is None
        and parsed.password is None
        and parsed.path in {"", "/"}
        and not parsed.params
        and not parsed.query
        and not parsed.fragment
        and parsed.hostname not in {"localhost", "127.0.0.1"}
    )


def _is_valid_allowed_host(value: str) -> bool:
    """Accept a hostname or a leading wildcard hostname, never a URL/path."""
    candidate = value[2:] if value.startswith("*.") else value
    return (
        bool(candidate)
        and "://" not in value
        and "/" not in value
        and "?" not in value
        and "#" not in value
        and "*" not in candidate
        and all(
            part
            and part.strip() == part
            and not part.startswith("-")
            and not part.endswith("-")
            and all(char.isalnum() or char == "-" for char in part)
            for part in candidate.split(".")
        )
    )


CORS_ORIGINS = [
    _normalize_origin(origin)
    for origin in _csv_env(
        "CORS_ORIGINS",
        os.getenv("FRONTEND_URL", "http://localhost:5173"),
    )
]
ALLOWED_HOSTS = _csv_env(
    "ALLOWED_HOSTS",
    "localhost,127.0.0.1,testserver",
)


def validate_production_settings() -> None:
    """Fail clearly instead of silently booting with unsafe production defaults."""
    if ENVIRONMENT != "production":
        return
    errors: list[str] = []
    if not IS_POSTGRES:
        errors.append("DATABASE_URL phải là PostgreSQL trong production.")
    if DATABASE_HOST in {"", "localhost", "127.0.0.1", "::1"}:
        errors.append("DATABASE_URL production không được trỏ tới database cục bộ.")
    if IS_NEON_POOLER:
        errors.append(
            "DATABASE_URL phải dùng Neon direct endpoint, không dùng hostname "
            "có '-pooler' vì deploy migration dùng session advisory lock."
        )
    if IS_POSTGRES and DATABASE_SSLMODE not in {"require", "verify-ca", "verify-full"}:
        errors.append("DATABASE_URL production phải bật TLS bằng sslmode=require.")
    if len(JWT_SECRET) < 32 or JWT_SECRET in {
        "development-only-change-me",
        "generate-a-random-secret-with-at-least-32-characters",
    }:
        errors.append("JWT_SECRET_KEY phải là chuỗi bí mật ngẫu nhiên tối thiểu 32 ký tự.")
    if not CORS_ORIGINS or any(
        origin == "*" or not _is_https_origin(origin)
        for origin in CORS_ORIGINS
    ):
        errors.append(
            "CORS_ORIGINS chỉ được chứa origin HTTPS production cụ thể, "
            "không kèm path/query/fragment."
        )
    local_hosts = {"localhost", "127.0.0.1", "testserver"}
    if (
        not ALLOWED_HOSTS
        or "*" in ALLOWED_HOSTS
        or any(not _is_valid_allowed_host(host) for host in ALLOWED_HOSTS)
        or not any(host not in local_hosts for host in ALLOWED_HOSTS)
    ):
        errors.append(
            "ALLOWED_HOSTS phải chứa hostname production và không dùng wildcard toàn cục."
        )
    if errors:
        raise RuntimeError("Cấu hình production không hợp lệ: " + " ".join(errors))


def _login_key(request: Request, username: str) -> str:
    host = request.client.host if request.client else "unknown"
    return f"{host}:{username.strip().lower()}"


def check_login_rate_limit(key: str) -> None:
    now = time.monotonic()
    window_seconds = int(os.getenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "300"))
    max_failures = int(os.getenv("LOGIN_RATE_LIMIT_MAX_FAILURES", "10"))
    with login_attempts_lock:
        failures = login_attempts.get(key)
        if failures is None:
            return
        while failures and now - failures[0] > window_seconds:
            failures.popleft()
        if not failures:
            login_attempts.pop(key, None)
            return
        if len(failures) >= max_failures:
            retry_after = max(1, round(window_seconds - (now - failures[0])))
            raise HTTPException(
                429,
                "Đăng nhập thất bại quá nhiều lần. Vui lòng thử lại sau.",
                headers={"Retry-After": str(retry_after)},
            )


def record_login_failure(key: str) -> None:
    with login_attempts_lock:
        if key not in login_attempts and len(login_attempts) >= 5_000:
            login_attempts.pop(next(iter(login_attempts)))
        login_attempts[key].append(time.monotonic())


def clear_login_failures(key: str) -> None:
    with login_attempts_lock:
        login_attempts.pop(key, None)


def run_student_code(source_code: str, sample_input: str):
    if not code_runner_enabled:
        raise HTTPException(
            503,
            "Chức năng chạy code đang tắt trên môi trường này vì lý do an toàn.",
        )
    if not code_runner_slots.acquire(blocking=False):
        raise HTTPException(
            429,
            "Máy chạy code đang bận. Em hãy thử lại sau ít giây.",
            headers={"Retry-After": "3"},
        )
    try:
        return run_python(source_code, sample_input)
    finally:
        code_runner_slots.release()


def check_code_run_rate_limit(user_id: int) -> None:
    now = time.monotonic()
    window_seconds = int(os.getenv("CODE_RUNNER_RATE_WINDOW_SECONDS", "60"))
    max_requests = int(os.getenv("CODE_RUNNER_RATE_MAX_REQUESTS", "20"))
    with code_run_requests_lock:
        requests = code_run_requests[user_id]
        while requests and now - requests[0] > window_seconds:
            requests.popleft()
        if len(requests) >= max_requests:
            retry_after = max(1, round(window_seconds - (now - requests[0])))
            raise HTTPException(
                429,
                "Em đã chạy code quá nhanh. Vui lòng chờ một chút rồi thử lại.",
                headers={"Retry-After": str(retry_after)},
            )
        requests.append(now)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginIn(StrictModel):
    username: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=1, max_length=200)


class SourceCodeIn(StrictModel):
    source_code: str = Field(min_length=1, max_length=20_000)


class RunExerciseIn(SourceCodeIn):
    sample_input: str = Field(default="", max_length=4_000)


class GradeIn(StrictModel):
    score: float = Field(ge=0)
    teacher_comment: str = Field(max_length=3_000)
    lock_grade: bool = False


class SourceCreateIn(StrictModel):
    title: str = Field(min_length=2, max_length=240)
    publisher: str = Field(min_length=2, max_length=160)
    author: Optional[str] = Field(default=None, max_length=160)
    url: str = Field(min_length=12, max_length=2_000)
    source_type: SourceType
    python_version: str = Field(default=PYTHON_VERSION, max_length=20)
    license: Optional[str] = Field(default=None, max_length=160)
    is_primary_source: bool = False
    domain_approved: bool = False


class SourcePatchIn(StrictModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=240)
    publisher: Optional[str] = Field(default=None, min_length=2, max_length=160)
    author: Optional[str] = Field(default=None, max_length=160)
    url: Optional[str] = Field(default=None, min_length=12, max_length=2_000)
    source_type: Optional[SourceType] = None
    python_version: Optional[str] = Field(default=None, max_length=20)
    license: Optional[str] = Field(default=None, max_length=160)
    accessed_at: Optional[datetime] = None
    is_primary_source: Optional[bool] = None
    is_active: Optional[bool] = None
    domain_approved: Optional[bool] = None


class LessonStatusIn(StrictModel):
    content_status: ContentStatus


def _json_list(value: str) -> list[str]:
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except (TypeError, json.JSONDecodeError):
        return []


def _published(lesson: Lesson) -> bool:
    return (
        lesson.content_status == ContentStatus.PUBLISHED.value
        and lesson.teacher_approved
    )


def is_unlocked(db: Session, student_id: int, lesson: Lesson) -> bool:
    """The first published lesson in each level is open; later ones are sequential."""
    ordered = db.scalars(
        select(Lesson)
        .where(
            Lesson.level_id == lesson.level_id,
            Lesson.content_status == ContentStatus.PUBLISHED.value,
            Lesson.teacher_approved.is_(True),
        )
        .order_by(Lesson.lesson_number)
    ).all()
    try:
        index = next(i for i, item in enumerate(ordered) if item.id == lesson.id)
    except StopIteration:
        return False
    if index == 0:
        return True
    previous = ordered[index - 1]
    progress = db.scalar(
        select(LessonProgress).where(
            LessonProgress.student_id == student_id,
            LessonProgress.lesson_id == previous.id,
            LessonProgress.status == ProgressStatus.COMPLETED.value,
        )
    )
    return progress is not None


def _require_lesson_access(
    db: Session, user: User, lesson: Optional[Lesson]
) -> Lesson:
    if not lesson:
        raise HTTPException(404, "Không tìm thấy bài học.")
    if user.role == Role.STUDENT.value:
        if not _published(lesson):
            raise HTTPException(404, "Bài học chưa được xuất bản.")
        if not is_unlocked(db, user.id, lesson):
            raise HTTPException(403, "Hãy hoàn thành bài ngay trước đó trong level.")
    elif user.role != Role.TEACHER.value:
        raise HTTPException(403, "Vai trò này không có quyền truy cập nội dung học.")
    return lesson


def serialize_source(source: LessonSource, admin: bool = False) -> dict:
    data = {
        "id": source.id,
        "title": source.title,
        "publisher": source.publisher,
        "author": source.author,
        "url": source.url,
        "source_type": source.source_type,
        "python_version": source.python_version,
        "license": source.license,
        "accessed_at": source.accessed_at,
        "is_primary_source": source.is_primary_source,
    }
    if admin:
        data |= {
            "lesson_id": source.lesson_id,
            "lesson_title": source.lesson.title,
            "last_checked_at": source.last_checked_at,
            "is_active": source.is_active,
            "domain_approved": source.domain_approved,
            "check_status": source.check_status,
        }
    return data


def serialize_example(example: LessonExample) -> dict:
    return {
        "id": example.id,
        "title": example.title,
        "example_type": example.example_type,
        "objective": example.objective,
        "situation": example.situation,
        "source_code": example.source_code,
        "sample_input": example.sample_input,
        "expected_output": example.expected_output,
        "explanation": example.explanation,
        "concepts": _json_list(example.concepts),
        "extension_question": example.extension_question,
        "order_index": example.order_index,
    }


def serialize_submission(submission: Submission) -> dict:
    return {
        "id": submission.id,
        "exercise_id": submission.exercise_id,
        "student_id": submission.student_id,
        "source_code": submission.source_code,
        "submitted_at": submission.submitted_at,
        "status": submission.status,
        "score": submission.score,
        "teacher_comment": submission.teacher_comment,
        "is_grade_locked": submission.is_grade_locked,
    }


def serialize_exercise(
    exercise: Exercise, submission: Optional[Submission] = None
) -> dict:
    return {
        "id": exercise.id,
        "lesson_id": exercise.lesson_id,
        "title": exercise.title,
        "exercise_type": exercise.exercise_type,
        "description": exercise.description,
        "input_description": exercise.input_description,
        "output_description": exercise.output_description,
        "constraints": exercise.constraints,
        "sample_inputs": _json_list(exercise.sample_inputs),
        "sample_outputs": _json_list(exercise.sample_outputs),
        "starter_code": exercise.starter_code,
        "hints": _json_list(exercise.hints),
        "difficulty": exercise.difficulty,
        "max_score": exercise.max_score,
        "retry_policy": exercise.retry_policy,
        "order_index": exercise.order_index,
        "is_required": exercise.is_required,
        "estimated_minutes": exercise.estimated_minutes,
        "grading_criteria": exercise.grading_criteria
        if exercise.exercise_type == ExerciseType.HOMEWORK.value
        else None,
        "assessed_concepts": exercise.assessed_concepts,
        "submission": serialize_submission(submission) if submission else None,
    }


def _lesson_collections(
    db: Session, lesson: Lesson, user: User
) -> tuple[list, list, list]:
    examples = db.scalars(
        select(LessonExample)
        .where(
            LessonExample.lesson_id == lesson.id,
            LessonExample.is_active.is_(True),
        )
        .order_by(LessonExample.order_index)
    ).all()
    exercises = db.scalars(
        select(Exercise)
        .where(Exercise.lesson_id == lesson.id, Exercise.is_active.is_(True))
        .order_by(Exercise.order_index)
    ).all()
    sources = db.scalars(
        select(LessonSource)
        .where(
            LessonSource.lesson_id == lesson.id,
            LessonSource.is_active.is_(True),
        )
        .order_by(LessonSource.is_primary_source.desc(), LessonSource.id)
    ).all()
    submissions: dict[int, Submission] = {}
    if user.role == Role.STUDENT.value:
        submissions = {
            item.exercise_id: item
            for item in db.scalars(
                select(Submission).where(
                    Submission.student_id == user.id,
                    Submission.exercise_id.in_([item.id for item in exercises]),
                )
            ).all()
        }
    return (
        [serialize_example(item) for item in examples],
        [serialize_exercise(item, submissions.get(item.id)) for item in exercises],
        [serialize_source(item) for item in sources],
    )


def serialize_lesson(db: Session, lesson: Lesson, user: User) -> dict:
    examples, exercises, sources = _lesson_collections(db, lesson, user)
    return {
        "id": lesson.id,
        "level_id": lesson.level_id,
        "level_number": lesson.level.level_number,
        "lesson_number": lesson.lesson_number,
        "title": lesson.title,
        "summary": lesson.summary,
        "objectives": lesson.objectives.splitlines(),
        "prerequisites": lesson.prerequisites,
        "theory_content": lesson.theory_content,
        "common_mistakes": lesson.common_mistakes.splitlines(),
        "lesson_summary": lesson.lesson_summary,
        "python_version": lesson.python_version,
        "estimated_duration": lesson.estimated_duration,
        "difficulty": lesson.difficulty,
        "updated_at": lesson.updated_at,
        "content_status": lesson.content_status
        if user.role == Role.TEACHER.value
        else None,
        "examples": examples,
        "exercises": exercises,
        "sources": sources,
    }


def _prepare_existing_schema() -> None:
    """Non-destructively bridge databases created by the original prototype."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    if not tables:
        return
    with engine.begin() as connection:
        if "submissions" in tables:
            columns = {item["name"] for item in inspector.get_columns("submissions")}
            if "assignment_id" in columns and "exercise_id" not in columns:
                if "legacy_submissions" not in tables:
                    connection.execute(
                        text("ALTER TABLE submissions RENAME TO legacy_submissions")
                    )
        if "lessons" in tables:
            columns = {item["name"] for item in inspector.get_columns("lessons")}
            additions = {
                "prerequisites": "TEXT NOT NULL DEFAULT 'Không có'",
                "lesson_summary": "TEXT NOT NULL DEFAULT ''",
                "python_version": "VARCHAR(20) NOT NULL DEFAULT '3.12+'",
                "estimated_duration": "VARCHAR(80) NOT NULL DEFAULT '60 phút'",
                "difficulty": "VARCHAR(20) NOT NULL DEFAULT 'CƠ BẢN'",
                "content_status": "VARCHAR(20) NOT NULL DEFAULT 'DRAFT'",
                "content_version": "VARCHAR(30) NOT NULL DEFAULT '1'",
                "updated_at": "DATETIME",
                "teacher_approved": "BOOLEAN NOT NULL DEFAULT 0",
                "approved_by": "INTEGER",
                "approved_at": "DATETIME",
                "published_at": "DATETIME",
            }
            for name, definition in additions.items():
                if name not in columns:
                    connection.execute(
                        text(f"ALTER TABLE lessons ADD COLUMN {name} {definition}")
                    )


def _parse_datetime(value) -> Optional[datetime]:
    if value is None or isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return utc_now()


def _populate_expected_outputs(row: dict) -> None:
    inputs = _json_list(row["sample_inputs"])
    outputs: list[str] = []
    for sample_input in inputs:
        result = run_python(row["solution_code"], sample_input)
        if result.exit_code != 0:
            raise RuntimeError(
                f"Seed exercise không chạy được: {row['title']}: {result.stderr}"
            )
        outputs.append(result.stdout)
    row["sample_outputs"] = json.dumps(outputs, ensure_ascii=False)


def seed() -> None:
    """Idempotently install the authored v2 curriculum without overwriting reviews."""
    db = SessionLocal()
    try:
        if db.scalar(
            select(User.id).where(
                User.role == Role.ADMIN.value,
                User.deleted_at.is_(None),
            )
        ) is None:
            admin_username = os.getenv("INITIAL_ADMIN_USERNAME", "")
            admin_full_name = os.getenv("INITIAL_ADMIN_FULL_NAME", "")
            admin_password = os.getenv("INITIAL_ADMIN_PASSWORD", "")
            if not admin_username or not admin_full_name or not admin_password:
                raise RuntimeError(
                    "Database chưa có Admin. Hãy chạy "
                    "`python -m app.scripts.create_initial_admin` để tạo Admin "
                    "tương tác, hoặc đặt INITIAL_ADMIN_USERNAME, "
                    "INITIAL_ADMIN_FULL_NAME và INITIAL_ADMIN_PASSWORD trước khi seed."
                )
            create_initial_admin(
                db,
                username=admin_username,
                full_name=admin_full_name,
                password=admin_password,
                email=os.getenv("INITIAL_ADMIN_EMAIL") or None,
            )

        user_specs = [
            (
                "teacher01",
                "Cô Nguyễn Minh Anh",
                Role.TEACHER.value,
                "DEMO_TEACHER_PASSWORD",
            ),
            (
                "student01",
                "Nguyễn Văn An",
                Role.STUDENT.value,
                "DEMO_STUDENT_PASSWORD",
            ),
            (
                "student02",
                "Trần Thu Hà",
                Role.STUDENT.value,
                "DEMO_STUDENT_PASSWORD",
            ),
        ]
        for username, full_name, role, password_variable in user_specs:
            if not db.scalar(select(User).where(User.username == username)):
                password = os.getenv(password_variable, "")
                if not is_strong_password(password):
                    raise RuntimeError(
                        f"{password_variable} phải có ít nhất 12 ký tự, gồm chữ "
                        "hoa, chữ thường, số và ký tự đặc biệt trước khi seed."
                    )
                db.add(
                    User(
                        username=username,
                        full_name=full_name,
                        role=role,
                        password_hash=hash_password(password),
                    )
                )
        db.flush()
        teacher = db.scalar(select(User).where(User.username == "teacher01"))
        for demo_student_username in ("student01", "student02"):
            demo_student = db.scalar(
                select(User).where(User.username == demo_student_username)
            )
            if demo_student and not db.scalar(
                select(TeacherStudentAssignment).where(
                    TeacherStudentAssignment.student_id == demo_student.id
                )
            ):
                db.add(
                    TeacherStudentAssignment(
                        teacher_id=teacher.id,
                        student_id=demo_student.id,
                        class_name=os.getenv(
                            "DEMO_CLASS_NAME", "Lớp Python THCS"
                        ),
                    )
                )
        now = utc_now()

        for level_number, (level_title, specs) in enumerate(COURSE, 1):
            level = db.scalar(
                select(Level).where(Level.level_number == level_number)
            )
            if not level:
                level = Level(
                    level_number=level_number,
                    title=f"Level {level_number}: {level_title}",
                    description=f"10 bài thực hành về {level_title.lower()}.",
                    order_index=level_number,
                )
                db.add(level)
                db.flush()
            else:
                level.title = f"Level {level_number}: {level_title}"
                level.description = f"10 bài thực hành về {level_title.lower()}."
                level.order_index = level_number

            for lesson_number, spec in enumerate(specs, 1):
                lesson = db.scalar(
                    select(Lesson).where(
                        Lesson.level_id == level.id,
                        Lesson.lesson_number == lesson_number,
                    )
                )
                is_new = lesson is None
                if is_new:
                    lesson = Lesson(
                        level_id=level.id,
                        lesson_number=lesson_number,
                        title=spec.title,
                        summary="",
                        objectives="",
                        theory_content="",
                        common_mistakes="",
                        lesson_summary="",
                    )
                    db.add(lesson)
                    db.flush()
                has_structured_content = (
                    db.scalar(
                        select(func.count(LessonExample.id)).where(
                            LessonExample.lesson_id == lesson.id
                        )
                    )
                    or 0
                ) >= 6
                needs_content_upgrade = (
                    is_new
                    or not has_structured_content
                    or lesson.content_version != CONTENT_VERSION
                )
                if needs_content_upgrade:
                    lesson.title = spec.title
                    lesson.summary = (
                        f"Học {spec.concept} qua lý thuyết ngắn, sáu ví dụ và tám bài tập."
                    )
                    lesson.objectives = build_objectives(spec)
                    lesson.prerequisites = build_prerequisites(
                        level_number, lesson_number
                    )
                    lesson.theory_content = build_theory(level_title, spec)
                    lesson.common_mistakes = build_common_mistakes(spec)
                    lesson.lesson_summary = (
                        f"Em đã luyện {spec.concept}, cú pháp `{spec.syntax}`, "
                        "cách dự đoán output và quy trình tìm lỗi từng bước."
                    )
                    lesson.python_version = PYTHON_VERSION
                    lesson.estimated_duration = (
                        "Lý thuyết 15 phút · Ví dụ 20 phút · "
                        "Luyện tập 25 phút · Bài về nhà 25 phút"
                    )
                    lesson.difficulty = (
                        "CƠ BẢN"
                        if level_number <= 2
                        else "VỪA"
                        if level_number <= 4
                        else "NÂNG CAO"
                    )
                    lesson.content_status = ContentStatus.PUBLISHED.value
                    lesson.content_version = CONTENT_VERSION
                    lesson.teacher_approved = True
                    lesson.approved_by = teacher.id
                    lesson.approved_at = now
                    lesson.published_at = now
                    lesson.updated_at = now

                existing_examples = {
                    item.order_index: item
                    for item in db.scalars(
                        select(LessonExample).where(
                            LessonExample.lesson_id == lesson.id
                        )
                    ).all()
                }
                for row in build_examples(level_number, lesson_number, spec):
                    item = existing_examples.get(row["order_index"])
                    if not item or needs_content_upgrade:
                        result = run_python(row["source_code"], row["sample_input"])
                        if result.exit_code != 0:
                            raise RuntimeError(
                                f"Seed example không chạy được: {spec.title}: {result.stderr}"
                            )
                        row["expected_output"] = result.stdout
                        if not item:
                            db.add(LessonExample(lesson_id=lesson.id, **row))
                        else:
                            for key, value in row.items():
                                setattr(item, key, value)

                existing_exercises = {
                    item.order_index: item
                    for item in db.scalars(
                        select(Exercise).where(Exercise.lesson_id == lesson.id)
                    ).all()
                }
                for row in build_exercises(level_number, lesson_number, spec):
                    item = existing_exercises.get(row["order_index"])
                    if not item or needs_content_upgrade:
                        _populate_expected_outputs(row)
                        if not item:
                            db.add(Exercise(lesson_id=lesson.id, **row))
                        else:
                            for key, value in row.items():
                                setattr(item, key, value)

                existing_sources = {
                    item.url: item
                    for item in db.scalars(
                        select(LessonSource).where(
                            LessonSource.lesson_id == lesson.id
                        )
                    ).all()
                }
                for row in build_sources(level_number):
                    if row["url"] not in existing_sources:
                        db.add(LessonSource(lesson_id=lesson.id, **row))
                    elif needs_content_upgrade:
                        item = existing_sources[row["url"]]
                        for key, value in row.items():
                            if key not in {
                                "last_checked_at",
                                "check_status",
                                "is_active",
                            }:
                                setattr(item, key, value)

        db.flush()
        _migrate_legacy_submissions(db)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _migrate_legacy_submissions(db: Session) -> None:
    tables = set(inspect(engine).get_table_names())
    if "legacy_submissions" not in tables or "assignments" not in tables:
        return
    rows = db.execute(
        text(
            "SELECT s.*, a.lesson_id FROM legacy_submissions s "
            "JOIN assignments a ON a.id = s.assignment_id"
        )
    ).mappings()
    for row in rows:
        homework = db.scalar(
            select(Exercise).where(
                Exercise.lesson_id == row["lesson_id"],
                Exercise.exercise_type == ExerciseType.HOMEWORK.value,
            )
        )
        if not homework:
            continue
        exists = db.scalar(
            select(Submission).where(
                Submission.exercise_id == homework.id,
                Submission.student_id == row["student_id"],
            )
        )
        if exists:
            continue
        db.add(
            Submission(
                exercise_id=homework.id,
                student_id=row["student_id"],
                source_code=row["source_code"],
                submitted_at=_parse_datetime(row["submitted_at"]) or utc_now(),
                status=row["status"],
                score=row["score"],
                teacher_comment=row["teacher_comment"],
                graded_by=row["graded_by"],
                graded_at=_parse_datetime(row["graded_at"]),
                is_grade_locked=bool(row["is_grade_locked"]),
            )
        )


def bootstrap_database() -> None:
    """Legacy/test bootstrap; deployed services use Alembic plus the seed command."""
    _prepare_existing_schema()
    Base.metadata.create_all(engine)
    seed()
    if "alembic_version" not in set(inspect(engine).get_table_names()):
        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS alembic_version "
                    "(version_num VARCHAR(32) NOT NULL PRIMARY KEY)"
                )
            )
            connection.execute(
                text(
                    (
                        "INSERT OR IGNORE INTO alembic_version (version_num) "
                        f"VALUES ('{ALEMBIC_HEAD}')"
                    )
                    if IS_SQLITE
                    else (
                        "INSERT INTO alembic_version (version_num) "
                        f"VALUES ('{ALEMBIC_HEAD}') "
                        "ON CONFLICT (version_num) DO NOTHING"
                    )
                )
            )


def verify_database_ready() -> None:
    """Check connectivity and migration state without mutating the database."""
    required_tables = {
        "alembic_version",
        "users",
        "levels",
        "lessons",
        "lesson_examples",
        "exercises",
        "lesson_sources",
        "practice_attempts",
        "submissions",
        "teacher_student_assignments",
        "account_audit_logs",
    }
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        tables = set(inspect(connection).get_table_names())
        missing = sorted(required_tables - tables)
        if missing:
            raise RuntimeError(
                "Database chưa migrate; thiếu bảng: " + ", ".join(missing)
            )
        revisions = {
            row[0]
            for row in connection.execute(
                text("SELECT version_num FROM alembic_version")
            )
        }
        if ALEMBIC_HEAD not in revisions:
            raise RuntimeError(
                f"Database chưa ở Alembic head {ALEMBIC_HEAD}; "
                f"revision hiện tại: {sorted(revisions) or ['trống']}."
            )


def verify_database_connection() -> None:
    """Lightweight runtime readiness check after startup validated the schema."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        revision = connection.scalar(
            text("SELECT version_num FROM alembic_version")
        )
        if revision != ALEMBIC_HEAD:
            raise RuntimeError(
                f"Database revision không khớp; cần {ALEMBIC_HEAD}."
            )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    validate_production_settings()
    verify_database_ready()
    logger.info("Database sẵn sàng tại Alembic revision %s", ALEMBIC_HEAD)
    yield


app = FastAPI(
    title="Python School API",
    version="2.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
app.include_router(account_router)


@app.middleware("http")
async def security_and_request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", "")
    if (
        not request_id
        or len(request_id) > 80
        or not all(char.isalnum() or char in "-_." for char in request_id)
    ):
        request_id = uuid4().hex
    request.state.request_id = request_id
    started = time.perf_counter()
    content_length = request.headers.get("Content-Length")
    max_request_bytes = int(os.getenv("MAX_REQUEST_BODY_BYTES", "65536"))
    if (
        request.method in {"POST", "PUT", "PATCH"}
        and content_length
        and content_length.isdigit()
        and int(content_length) > max_request_bytes
    ):
        response = JSONResponse(
            {"detail": "Nội dung request vượt quá giới hạn cho phép."},
            status_code=413,
        )
    else:
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "Unhandled request error: %s %s request_id=%s",
                request.method,
                request.url.path,
                request_id,
            )
            raise
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=(), payment=()"
    )
    if ENVIRONMENT == "production":
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
    logger.info(
        "%s %s -> %s (%d ms) request_id=%s",
        request.method,
        request.url.path,
        response.status_code,
        round((time.perf_counter() - started) * 1000),
        request_id,
    )
    return response


@app.get("/health")
def health():
    return {"status": "ok", "course_version": "2.0", "python_version": PYTHON_VERSION}


@app.get("/health/ready")
def readiness():
    try:
        verify_database_connection()
    except (RuntimeError, SQLAlchemyError):
        logger.exception("Readiness check thất bại")
        raise HTTPException(503, "Database chưa sẵn sàng.")
    return {
        "status": "ready",
        "database": "ok",
        "migration": ALEMBIC_HEAD,
    }


@app.post("/api/v1/auth/login")
def login(data: LoginIn, request: Request, db: DB):
    rate_limit_key = _login_key(request, data.username)
    check_login_rate_limit(rate_limit_key)
    normalized_username = data.username.strip().lower()
    user = db.scalar(
        select(User).where(func.lower(User.username) == normalized_username)
    )
    if (
        not user
        or not user.is_active
        or user.deleted_at is not None
        or not verify_password(data.password, user.password_hash)
    ):
        record_login_failure(rate_limit_key)
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu.")
    clear_login_failures(rate_limit_key)
    return {
        "access_token": token_for(user),
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "email": user.email,
            "phone": user.phone,
            "avatar_url": user.avatar_url,
            "must_change_password": user.must_change_password,
        },
    }


@app.get("/api/v1/auth/me")
def me(user: Annotated[User, Depends(current_user)]):
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "email": user.email,
        "phone": user.phone,
        "avatar_url": user.avatar_url,
        "must_change_password": user.must_change_password,
    }


@app.get("/api/v1/levels")
def levels(db: DB):
    result = []
    for level in db.scalars(select(Level).order_by(Level.order_index)).all():
        lesson_count = db.scalar(
            select(func.count(Lesson.id)).where(
                Lesson.level_id == level.id,
                Lesson.content_status == ContentStatus.PUBLISHED.value,
                Lesson.teacher_approved.is_(True),
            )
        )
        result.append(
            {
                "id": level.id,
                "level_number": level.level_number,
                "title": level.title,
                "description": level.description,
                "lesson_count": lesson_count or 0,
            }
        )
    return result


@app.get("/api/v1/levels/{level_id}/lessons")
def level_lessons(
    level_id: int, db: DB, user: Annotated[User, Depends(current_user)]
):
    if user.role not in {Role.STUDENT.value, Role.TEACHER.value}:
        raise HTTPException(403, "Vai trò này không có quyền truy cập nội dung học.")
    query = select(Lesson).where(Lesson.level_id == level_id)
    if user.role == Role.STUDENT.value:
        query = query.where(
            Lesson.content_status == ContentStatus.PUBLISHED.value,
            Lesson.teacher_approved.is_(True),
        )
    lessons = db.scalars(query.order_by(Lesson.lesson_number)).all()
    completed = (
        {
            item.lesson_id
            for item in db.scalars(
                select(LessonProgress).where(
                    LessonProgress.student_id == user.id,
                    LessonProgress.status == ProgressStatus.COMPLETED.value,
                )
            ).all()
        }
        if user.role == Role.STUDENT.value
        else set()
    )
    return [
        {
            "id": lesson.id,
            "lesson_number": lesson.lesson_number,
            "title": lesson.title,
            "summary": lesson.summary,
            "difficulty": lesson.difficulty,
            "estimated_duration": lesson.estimated_duration,
            "content_status": lesson.content_status
            if user.role == Role.TEACHER.value
            else None,
            "is_unlocked": user.role == Role.TEACHER.value
            or is_unlocked(db, user.id, lesson),
            "is_completed": lesson.id in completed,
        }
        for lesson in lessons
    ]


@app.get("/api/v1/lessons/{lesson_id}")
def lesson_detail(
    lesson_id: int, db: DB, user: Annotated[User, Depends(current_user)]
):
    lesson = _require_lesson_access(db, user, db.get(Lesson, lesson_id))
    if user.role == Role.STUDENT.value:
        progress = db.scalar(
            select(LessonProgress).where(
                LessonProgress.student_id == user.id,
                LessonProgress.lesson_id == lesson.id,
            )
        )
        if not progress:
            db.add(LessonProgress(student_id=user.id, lesson_id=lesson.id))
            db.commit()
    return serialize_lesson(db, lesson, user)


@app.get("/api/v1/lessons/{lesson_id}/sources")
def lesson_sources(
    lesson_id: int, db: DB, user: Annotated[User, Depends(current_user)]
):
    lesson = _require_lesson_access(db, user, db.get(Lesson, lesson_id))
    return [
        serialize_source(item)
        for item in db.scalars(
            select(LessonSource)
            .where(
                LessonSource.lesson_id == lesson.id,
                LessonSource.is_active.is_(True),
            )
            .order_by(LessonSource.is_primary_source.desc())
        ).all()
    ]


@app.get("/api/v1/lessons/{lesson_id}/examples")
def lesson_examples(
    lesson_id: int, db: DB, user: Annotated[User, Depends(current_user)]
):
    lesson = _require_lesson_access(db, user, db.get(Lesson, lesson_id))
    return [
        serialize_example(item)
        for item in db.scalars(
            select(LessonExample)
            .where(
                LessonExample.lesson_id == lesson.id,
                LessonExample.is_active.is_(True),
            )
            .order_by(LessonExample.order_index)
        ).all()
    ]


@app.get("/api/v1/lessons/{lesson_id}/examples/{example_id}")
def lesson_example(
    lesson_id: int,
    example_id: int,
    db: DB,
    user: Annotated[User, Depends(current_user)],
):
    _require_lesson_access(db, user, db.get(Lesson, lesson_id))
    item = db.get(LessonExample, example_id)
    if not item or item.lesson_id != lesson_id or not item.is_active:
        raise HTTPException(404, "Không tìm thấy ví dụ.")
    return serialize_example(item)


@app.get("/api/v1/lessons/{lesson_id}/exercises")
def lesson_exercises(
    lesson_id: int, db: DB, user: Annotated[User, Depends(current_user)]
):
    lesson = _require_lesson_access(db, user, db.get(Lesson, lesson_id))
    return _lesson_collections(db, lesson, user)[1]


@app.get("/api/v1/exercises/{exercise_id}")
def exercise_detail(
    exercise_id: int, db: DB, user: Annotated[User, Depends(current_user)]
):
    exercise = db.get(Exercise, exercise_id)
    if not exercise or not exercise.is_active:
        raise HTTPException(404, "Không tìm thấy bài tập.")
    _require_lesson_access(db, user, exercise.lesson)
    submission = (
        db.scalar(
            select(Submission).where(
                Submission.exercise_id == exercise.id,
                Submission.student_id == user.id,
            )
        )
        if user.role == Role.STUDENT.value
        else None
    )
    return serialize_exercise(exercise, submission)


@app.post("/api/v1/student/exercises/{exercise_id}/run", status_code=201)
def run_exercise(
    exercise_id: int, data: RunExerciseIn, db: DB, user: Student
):
    exercise = db.get(Exercise, exercise_id)
    if not exercise or not exercise.is_active:
        raise HTTPException(404, "Không tìm thấy bài luyện tập.")
    _require_lesson_access(db, user, exercise.lesson)
    if (
        exercise.exercise_type == ExerciseType.HOMEWORK.value
        or exercise.retry_policy != RetryPolicy.UNLIMITED.value
    ):
        raise HTTPException(
            409,
            detail={
                "code": "HOMEWORK_NOT_RUNNABLE",
                "message": "Bài tập về nhà không sử dụng endpoint luyện tập.",
            },
        )
    sample_input = data.sample_input
    if not sample_input:
        samples = _json_list(exercise.sample_inputs)
        sample_input = samples[0] if samples else ""
    check_code_run_rate_limit(user.id)
    try:
        result = run_student_code(data.source_code, sample_input)
    except UnsafeCodeError as exc:
        raise HTTPException(422, str(exc)) from exc
    expected = _json_list(exercise.sample_outputs)
    passed = result.exit_code == 0 and (
        not expected or outputs_match(result.stdout, expected[0])
    )
    attempt_number = (
        db.scalar(
            select(func.max(PracticeAttempt.attempt_number)).where(
                PracticeAttempt.exercise_id == exercise.id,
                PracticeAttempt.student_id == user.id,
            )
        )
        or 0
    ) + 1
    attempt = PracticeAttempt(
        exercise_id=exercise.id,
        student_id=user.id,
        source_code=data.source_code,
        result=json.dumps(
            {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.exit_code,
                "timed_out": result.timed_out,
            },
            ensure_ascii=False,
        ),
        passed=passed,
        attempt_number=attempt_number,
        execution_time_ms=result.execution_time_ms,
    )
    db.add(attempt)
    try:
        db.flush()
        retained_attempts = max(
            10, int(os.getenv("PRACTICE_ATTEMPT_RETENTION", "100"))
        )
        stale_ids = db.scalars(
            select(PracticeAttempt.id)
            .where(
                PracticeAttempt.exercise_id == exercise.id,
                PracticeAttempt.student_id == user.id,
            )
            .order_by(PracticeAttempt.attempt_number.desc())
            .offset(retained_attempts)
        ).all()
        if stale_ids:
            db.execute(
                delete(PracticeAttempt).where(PracticeAttempt.id.in_(stale_ids))
            )
        db.commit()
        db.refresh(attempt)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Lần chạy bị trùng, vui lòng chạy lại.") from exc
    return {
        "id": attempt.id,
        "attempt_number": attempt.attempt_number,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "exit_code": result.exit_code,
        "passed": passed,
        "execution_time_ms": result.execution_time_ms,
    }


@app.get("/api/v1/student/exercises/{exercise_id}/attempts")
def exercise_attempts(
    exercise_id: int,
    db: DB,
    user: Student,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    exercise = db.get(Exercise, exercise_id)
    if not exercise:
        raise HTTPException(404, "Không tìm thấy bài luyện tập.")
    _require_lesson_access(db, user, exercise.lesson)
    return [
        {
            "id": item.id,
            "attempt_number": item.attempt_number,
            "source_code": item.source_code,
            "result": json.loads(item.result),
            "passed": item.passed,
            "execution_time_ms": item.execution_time_ms,
            "created_at": item.created_at,
        }
        for item in db.scalars(
            select(PracticeAttempt)
            .where(
                PracticeAttempt.exercise_id == exercise_id,
                PracticeAttempt.student_id == user.id,
            )
            .order_by(PracticeAttempt.attempt_number.desc())
            .offset(offset)
            .limit(limit)
        ).all()
    ]


@app.post("/api/v1/student/exercises/{exercise_id}/submit", status_code=201)
def submit_homework(
    exercise_id: int, data: SourceCodeIn, db: DB, user: Student
):
    exercise = db.get(Exercise, exercise_id)
    if not exercise or not exercise.is_active:
        raise HTTPException(404, "Không tìm thấy bài tập về nhà.")
    _require_lesson_access(db, user, exercise.lesson)
    if (
        exercise.exercise_type != ExerciseType.HOMEWORK.value
        or exercise.retry_policy != RetryPolicy.SINGLE_SUBMISSION.value
    ):
        raise HTTPException(
            422,
            detail={
                "code": "EXERCISE_NOT_HOMEWORK",
                "message": "Chỉ bài tập về nhà mới được nộp chính thức.",
            },
        )
    if db.scalar(
        select(Submission).where(
            Submission.exercise_id == exercise_id,
            Submission.student_id == user.id,
        )
    ):
        raise HTTPException(
            409,
            detail={
                "code": "HOMEWORK_ALREADY_SUBMITTED",
                "message": "Bài tập về nhà đã được nộp và không thể nộp lại.",
            },
        )
    try:
        validate_source(data.source_code)
        samples = _json_list(exercise.sample_inputs)
        check_code_run_rate_limit(user.id)
        smoke = run_student_code(data.source_code, samples[0] if samples else "")
        if smoke.exit_code != 0:
            raise HTTPException(
                422,
                detail={
                    "code": "SOURCE_CODE_FAILED",
                    "message": smoke.stderr or "Chương trình chưa chạy thành công.",
                },
            )
    except UnsafeCodeError as exc:
        raise HTTPException(422, str(exc)) from exc
    submission = Submission(
        exercise_id=exercise_id,
        student_id=user.id,
        source_code=data.source_code,
    )
    db.add(submission)
    progress = db.scalar(
        select(LessonProgress).where(
            LessonProgress.student_id == user.id,
            LessonProgress.lesson_id == exercise.lesson_id,
        )
    )
    if not progress:
        progress = LessonProgress(
            student_id=user.id, lesson_id=exercise.lesson_id
        )
        db.add(progress)
    progress.status = ProgressStatus.COMPLETED.value
    progress.completed_at = utc_now()
    try:
        db.commit()
        db.refresh(submission)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            409,
            detail={
                "code": "HOMEWORK_ALREADY_SUBMITTED",
                "message": "Bài tập về nhà đã được nộp và không thể nộp lại.",
            },
        ) from exc
    return serialize_submission(submission)


@app.get("/api/v1/student/dashboard")
def student_dashboard(db: DB, user: Student):
    total = (
        db.scalar(
            select(func.count(Lesson.id)).where(
                Lesson.content_status == ContentStatus.PUBLISHED.value,
                Lesson.teacher_approved.is_(True),
            )
        )
        or 0
    )
    submissions = db.scalars(
        select(Submission).where(Submission.student_id == user.id)
    ).all()
    graded = [item.score for item in submissions if item.score is not None]
    return {
        "full_name": user.full_name,
        "completed": len(submissions),
        "submitted": len(submissions),
        "graded": len(graded),
        "average_score": round(sum(graded) / len(graded), 1) if graded else None,
        "progress_percent": round(len(submissions) / total * 100) if total else 0,
        "total_lessons": total,
    }


@app.get("/api/v1/student/submissions")
def student_submissions(
    db: DB,
    user: Student,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return [
        serialize_submission(item)
        for item in db.scalars(
            select(Submission)
            .where(Submission.student_id == user.id)
            .order_by(Submission.submitted_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
    ]


@app.get("/api/v1/teacher/dashboard")
def teacher_dashboard(db: DB, user: Teacher):
    managed_student_ids = managed_student_ids_query(user.id)
    students = (
        db.scalar(
            select(func.count(User.id)).where(
                User.id.in_(managed_student_ids),
                User.role == Role.STUDENT.value,
                User.is_active.is_(True),
                User.deleted_at.is_(None),
            )
        )
        or 0
    )
    submissions = db.scalars(
        select(Submission).where(Submission.student_id.in_(managed_student_ids))
    ).all()
    grades = [item.score for item in submissions if item.score is not None]
    incomplete_sources = (
        db.scalar(
            select(func.count(Lesson.id)).where(
                Lesson.id.in_(
                    select(Lesson.id)
                    .outerjoin(LessonSource)
                    .group_by(Lesson.id)
                    .having(func.count(LessonSource.id) < 2)
                )
            )
        )
        or 0
    )
    return {
        "students": students,
        "submissions": len(submissions),
        "pending": sum(
            item.status == SubmissionStatus.SUBMITTED.value for item in submissions
        ),
        "graded": len(grades),
        "average_score": round(sum(grades) / len(grades), 1) if grades else None,
        "lessons_missing_sources": incomplete_sources,
    }


@app.get("/api/v1/teacher/students")
def teacher_students(db: DB, user: Teacher):
    result = []
    for student in db.scalars(
        select(User).where(
            User.id.in_(managed_student_ids_query(user.id)),
            User.role == Role.STUDENT.value,
            User.deleted_at.is_(None),
        )
    ).all():
        submissions = db.scalars(
            select(Submission).where(Submission.student_id == student.id)
        ).all()
        scores = [item.score for item in submissions if item.score is not None]
        result.append(
            {
                "id": student.id,
                "full_name": student.full_name,
                "username": student.username,
                "is_active": student.is_active,
                "class_name": db.scalar(
                    select(TeacherStudentAssignment.class_name).where(
                        TeacherStudentAssignment.student_id == student.id,
                        TeacherStudentAssignment.teacher_id == user.id,
                    )
                ),
                "submitted": len(submissions),
                "average_score": round(sum(scores) / len(scores), 1)
                if scores
                else None,
            }
        )
    return result


@app.get("/api/v1/teacher/submissions")
def teacher_submissions(
    db: DB,
    user: Teacher,
    status_filter: Optional[str] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = select(Submission).where(
        Submission.student_id.in_(managed_student_ids_query(user.id))
    )
    if status_filter:
        query = query.where(Submission.status == status_filter)
    query = (
        query.order_by(Submission.submitted_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return [
        serialize_submission(item)
        | {
            "student_name": db.get(User, item.student_id).full_name,
            "lesson_title": item.exercise.lesson.title,
            "exercise_title": item.exercise.title,
        }
        for item in db.scalars(query).all()
    ]


@app.patch("/api/v1/teacher/submissions/{submission_id}/grade")
def grade_submission(
    submission_id: int, data: GradeIn, db: DB, user: Teacher
):
    submission = db.scalar(
        select(Submission).where(
            Submission.id == submission_id,
            Submission.student_id.in_(managed_student_ids_query(user.id)),
        )
    )
    if not submission:
        raise HTTPException(404, "Không tìm thấy bài nộp.")
    if submission.is_grade_locked:
        raise HTTPException(409, "Kết quả này đã bị khóa.")
    if data.score > submission.exercise.max_score:
        raise HTTPException(422, "Điểm vượt quá thang điểm.")
    submission.score = data.score
    submission.teacher_comment = data.teacher_comment
    submission.status = SubmissionStatus.GRADED.value
    submission.graded_by = user.id
    submission.graded_at = utc_now()
    submission.is_grade_locked = data.lock_grade
    db.commit()
    db.refresh(submission)
    return serialize_submission(submission)


def _validate_source_input(url: str, domain_approved: bool) -> str:
    parsed = urlparse(url)
    hostname = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not hostname:
        raise HTTPException(422, "Nguồn phải là URL HTTPS hợp lệ.")
    if hostname not in ALLOWED_SOURCE_DOMAINS and not domain_approved:
        raise HTTPException(
            422, "Domain ngoài danh sách ưu tiên phải được giáo viên phê duyệt."
        )
    return hostname


@app.get("/api/v1/teacher/content-sources")
def teacher_content_sources(db: DB, user: Teacher):
    return [
        serialize_source(item, admin=True)
        for item in db.scalars(
            select(LessonSource)
            .join(Lesson)
            .join(Level)
            .order_by(Level.order_index, Lesson.lesson_number, LessonSource.id)
        ).all()
    ]


@app.post("/api/v1/teacher/lessons/{lesson_id}/sources", status_code=201)
def create_lesson_source(
    lesson_id: int, data: SourceCreateIn, db: DB, user: Teacher
):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, "Không tìm thấy bài học.")
    _validate_source_input(data.url, data.domain_approved)
    source = LessonSource(
        lesson_id=lesson_id,
        **data.model_dump(mode="json"),
        accessed_at=utc_now(),
        check_status="NOT_CHECKED",
    )
    db.add(source)
    try:
        db.commit()
        db.refresh(source)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Nguồn này đã tồn tại trong bài học.") from exc
    return serialize_source(source, admin=True)


@app.patch("/api/v1/teacher/sources/{source_id}")
def update_lesson_source(
    source_id: int, data: SourcePatchIn, db: DB, user: Teacher
):
    source = db.get(LessonSource, source_id)
    if not source:
        raise HTTPException(404, "Không tìm thấy nguồn.")
    changes = data.model_dump(exclude_unset=True, mode="json")
    candidate_url = changes.get("url", source.url)
    approved = changes.get("domain_approved", source.domain_approved)
    _validate_source_input(candidate_url, approved)
    for field, value in changes.items():
        setattr(source, field, value)
    if "url" in changes:
        source.check_status = "NOT_CHECKED"
        source.last_checked_at = None
    try:
        db.commit()
        db.refresh(source)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Nguồn này đã tồn tại trong bài học.") from exc
    return serialize_source(source, admin=True)


@app.delete("/api/v1/teacher/sources/{source_id}")
def deactivate_lesson_source(source_id: int, db: DB, user: Teacher):
    source = db.get(LessonSource, source_id)
    if not source:
        raise HTTPException(404, "Không tìm thấy nguồn.")
    source.is_active = False
    db.commit()
    return {"id": source.id, "is_active": False, "message": "Đã vô hiệu hóa nguồn."}


@app.post("/api/v1/teacher/sources/{source_id}/check")
def check_lesson_source(source_id: int, db: DB, user: Teacher):
    source = db.get(LessonSource, source_id)
    if not source:
        raise HTTPException(404, "Không tìm thấy nguồn.")
    result = check_source_url(source.url, source.domain_approved)
    source.last_checked_at = utc_now()
    source.check_status = result["status"]
    if result["status"] == "ACTIVE":
        source.is_active = True
    db.commit()
    return result | {"source_id": source.id, "last_checked_at": source.last_checked_at}


@app.patch("/api/v1/teacher/lessons/{lesson_id}/status")
def update_lesson_status(
    lesson_id: int, data: LessonStatusIn, db: DB, user: Teacher
):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, "Không tìm thấy bài học.")
    if data.content_status in {
        ContentStatus.APPROVED,
        ContentStatus.PUBLISHED,
    }:
        issues = _lesson_validation_issues(db, lesson)
        if issues:
            raise HTTPException(
                422,
                detail={
                    "code": "CONTENT_NOT_READY",
                    "message": "Bài học chưa đạt tiêu chí.",
                    "issues": issues,
                },
            )
        lesson.teacher_approved = True
        lesson.approved_by = user.id
        lesson.approved_at = utc_now()
    if data.content_status == ContentStatus.PUBLISHED:
        lesson.published_at = utc_now()
    lesson.content_status = data.content_status.value
    db.commit()
    return {
        "id": lesson.id,
        "content_status": lesson.content_status,
        "teacher_approved": lesson.teacher_approved,
    }


def _lesson_validation_issues(db: Session, lesson: Lesson) -> list[str]:
    issues: list[str] = []
    objectives = [line for line in lesson.objectives.splitlines() if line.strip()]
    if not 3 <= len(objectives) <= 5:
        issues.append("Mục tiêu phải có từ 3 đến 5 mục.")
    word_count = len(lesson.theory_content.split())
    if not 300 <= word_count <= 700:
        issues.append("Lý thuyết phải dài từ 300 đến 700 từ.")
    examples = db.scalars(
        select(LessonExample).where(
            LessonExample.lesson_id == lesson.id,
            LessonExample.is_active.is_(True),
        )
    ).all()
    if len(examples) < 6:
        issues.append("Cần ít nhất 6 ví dụ.")
    required_types = {item.value for item in ExampleType}
    if not required_types.issubset({item.example_type for item in examples}):
        issues.append("Chưa đủ 6 loại ví dụ bắt buộc.")
    exercises = db.scalars(
        select(Exercise).where(
            Exercise.lesson_id == lesson.id, Exercise.is_active.is_(True)
        )
    ).all()
    counts = {
        kind.value: sum(item.exercise_type == kind.value for item in exercises)
        for kind in ExerciseType
    }
    expected = {
        ExerciseType.BASIC.value: 3,
        ExerciseType.APPLICATION.value: 2,
        ExerciseType.DEBUGGING.value: 1,
        ExerciseType.CHALLENGE.value: 1,
        ExerciseType.HOMEWORK.value: 1,
    }
    if counts != expected:
        issues.append("Cơ cấu bài tập chưa đúng 3-2-1-1-1.")
    sources = db.scalars(
        select(LessonSource).where(
            LessonSource.lesson_id == lesson.id,
            LessonSource.is_active.is_(True),
        )
    ).all()
    if len(sources) < 2:
        issues.append("Cần ít nhất 2 nguồn đang hoạt động.")
    if not any(
        item.source_type == SourceType.OFFICIAL_DOCUMENTATION.value
        for item in sources
    ):
        issues.append("Cần ít nhất 1 nguồn tài liệu chính thức.")
    return issues


@app.get("/api/v1/teacher/content-validation")
def teacher_content_validation(db: DB, user: Teacher):
    lessons = db.scalars(
        select(Lesson).join(Level).order_by(Level.order_index, Lesson.lesson_number)
    ).all()
    invalid = [
        {
            "lesson_id": lesson.id,
            "title": lesson.title,
            "issues": issues,
        }
        for lesson in lessons
        if (issues := _lesson_validation_issues(db, lesson))
    ]
    return {
        "levels": db.scalar(select(func.count(Level.id))) or 0,
        "lessons": len(lessons),
        "examples": db.scalar(select(func.count(LessonExample.id))) or 0,
        "exercises": db.scalar(select(func.count(Exercise.id))) or 0,
        "practice_exercises": db.scalar(
            select(func.count(Exercise.id)).where(
                Exercise.exercise_type != ExerciseType.HOMEWORK.value
            )
        )
        or 0,
        "homework": db.scalar(
            select(func.count(Exercise.id)).where(
                Exercise.exercise_type == ExerciseType.HOMEWORK.value
            )
        )
        or 0,
        "sources": db.scalar(select(func.count(LessonSource.id))) or 0,
        "invalid_lessons": invalid,
    }
