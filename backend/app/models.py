"""Database models for the Python School course platform."""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Index,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Role(str, Enum):
    TEACHER = "TEACHER"
    STUDENT = "STUDENT"


class SubmissionStatus(str, Enum):
    SUBMITTED = "SUBMITTED"
    GRADED = "GRADED"


class ProgressStatus(str, Enum):
    STARTED = "STARTED"
    COMPLETED = "COMPLETED"


class ContentStatus(str, Enum):
    DRAFT = "DRAFT"
    REVIEWING = "REVIEWING"
    APPROVED = "APPROVED"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class SourceType(str, Enum):
    OFFICIAL_DOCUMENTATION = "OFFICIAL_DOCUMENTATION"
    EDUCATIONAL_PROJECT = "EDUCATIONAL_PROJECT"
    STYLE_GUIDE = "STYLE_GUIDE"
    REFERENCE = "REFERENCE"
    OTHER = "OTHER"


class ExampleType(str, Enum):
    INTRODUCTION = "INTRODUCTION"
    INPUT_OUTPUT = "INPUT_OUTPUT"
    REAL_LIFE = "REAL_LIFE"
    REVIEW = "REVIEW"
    DEBUGGING = "DEBUGGING"
    CHALLENGE = "CHALLENGE"


class ExerciseType(str, Enum):
    BASIC = "BASIC"
    APPLICATION = "APPLICATION"
    DEBUGGING = "DEBUGGING"
    CHALLENGE = "CHALLENGE"
    HOMEWORK = "HOMEWORK"


class RetryPolicy(str, Enum):
    UNLIMITED = "UNLIMITED"
    SINGLE_SUBMISSION = "SINGLE_SUBMISSION"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    role: Mapped[str] = mapped_column(String(10))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Level(Base):
    __tablename__ = "levels"

    id: Mapped[int] = mapped_column(primary_key=True)
    level_number: Mapped[int] = mapped_column(unique=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    order_index: Mapped[int] = mapped_column()
    lessons: Mapped[list["Lesson"]] = relationship(
        back_populates="level", cascade="all, delete-orphan"
    )


class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (UniqueConstraint("level_id", "lesson_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    level_id: Mapped[int] = mapped_column(ForeignKey("levels.id"))
    lesson_number: Mapped[int] = mapped_column()
    title: Mapped[str] = mapped_column(String(150))
    summary: Mapped[str] = mapped_column(Text)
    objectives: Mapped[str] = mapped_column(Text)
    prerequisites: Mapped[str] = mapped_column(Text, default="Không có")
    theory_content: Mapped[str] = mapped_column(Text)
    common_mistakes: Mapped[str] = mapped_column(Text)
    lesson_summary: Mapped[str] = mapped_column(Text)
    python_version: Mapped[str] = mapped_column(String(20), default="3.12+")
    estimated_duration: Mapped[str] = mapped_column(String(80), default="60 phút")
    difficulty: Mapped[str] = mapped_column(String(20), default="CƠ BẢN")
    content_status: Mapped[str] = mapped_column(
        String(20), default=ContentStatus.DRAFT.value
    )
    content_version: Mapped[str] = mapped_column(String(30), default="1")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )
    teacher_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    approved_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    level: Mapped[Level] = relationship(back_populates="lessons")
    examples: Mapped[list["LessonExample"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan"
    )
    exercises: Mapped[list["Exercise"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan"
    )
    sources: Mapped[list["LessonSource"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan"
    )


class LessonSource(Base):
    __tablename__ = "lesson_sources"
    __table_args__ = (UniqueConstraint("lesson_id", "url"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id"))
    title: Mapped[str] = mapped_column(String(240))
    publisher: Mapped[str] = mapped_column(String(160))
    author: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    url: Mapped[str] = mapped_column(Text)
    source_type: Mapped[str] = mapped_column(String(40))
    python_version: Mapped[str] = mapped_column(String(20), default="3.12+")
    license: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    accessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_primary_source: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    domain_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    check_status: Mapped[str] = mapped_column(String(30), default="NOT_CHECKED")

    lesson: Mapped[Lesson] = relationship(back_populates="sources")


class LessonExample(Base):
    __tablename__ = "lesson_examples"
    __table_args__ = (
        UniqueConstraint("lesson_id", "order_index"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id"))
    title: Mapped[str] = mapped_column(String(180))
    example_type: Mapped[str] = mapped_column(String(30))
    objective: Mapped[str] = mapped_column(Text)
    situation: Mapped[str] = mapped_column(Text)
    source_code: Mapped[str] = mapped_column(Text)
    sample_input: Mapped[str] = mapped_column(Text, default="")
    expected_output: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)
    concepts: Mapped[str] = mapped_column(Text)
    extension_question: Mapped[str] = mapped_column(Text)
    order_index: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    lesson: Mapped[Lesson] = relationship(back_populates="examples")


class Exercise(Base):
    __tablename__ = "exercises"
    __table_args__ = (
        UniqueConstraint("lesson_id", "order_index"),
        CheckConstraint(
            "(exercise_type = 'HOMEWORK' AND retry_policy = 'SINGLE_SUBMISSION') "
            "OR (exercise_type != 'HOMEWORK' AND retry_policy = 'UNLIMITED')",
            name="ck_exercise_retry_policy",
        ),
        Index(
            "uq_active_homework_per_lesson",
            "lesson_id",
            unique=True,
            sqlite_where=text("exercise_type = 'HOMEWORK' AND is_active = 1"),
            postgresql_where=text("exercise_type = 'HOMEWORK' AND is_active = true"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id"))
    title: Mapped[str] = mapped_column(String(180))
    exercise_type: Mapped[str] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(Text)
    input_description: Mapped[str] = mapped_column(Text, default="Không có")
    output_description: Mapped[str] = mapped_column(Text)
    constraints: Mapped[str] = mapped_column(Text)
    sample_inputs: Mapped[str] = mapped_column(Text, default="[]")
    sample_outputs: Mapped[str] = mapped_column(Text, default="[]")
    starter_code: Mapped[str] = mapped_column(Text)
    hints: Mapped[str] = mapped_column(Text, default="[]")
    solution_code: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)
    grading_criteria: Mapped[str] = mapped_column(Text)
    assessed_concepts: Mapped[str] = mapped_column(Text)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=10)
    difficulty: Mapped[str] = mapped_column(String(20))
    max_score: Mapped[float] = mapped_column(Float, default=10)
    retry_policy: Mapped[str] = mapped_column(String(30))
    order_index: Mapped[int] = mapped_column(Integer)
    is_required: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    lesson: Mapped[Lesson] = relationship(back_populates="exercises")
    attempts: Mapped[list["PracticeAttempt"]] = relationship(
        back_populates="exercise", cascade="all, delete-orphan"
    )


class PracticeAttempt(Base):
    __tablename__ = "practice_attempts"
    __table_args__ = (
        UniqueConstraint("exercise_id", "student_id", "attempt_number"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    source_code: Mapped[str] = mapped_column(Text)
    result: Mapped[str] = mapped_column(Text)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)
    attempt_number: Mapped[int] = mapped_column(Integer)
    execution_time_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    exercise: Mapped[Exercise] = relationship(back_populates="attempts")


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint(
            "exercise_id", "student_id", name="uq_student_homework_submission"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    source_code: Mapped[str] = mapped_column(Text)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )
    status: Mapped[str] = mapped_column(
        String(15), default=SubmissionStatus.SUBMITTED.value
    )
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    teacher_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    graded_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    graded_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_grade_locked: Mapped[bool] = mapped_column(Boolean, default=False)

    exercise: Mapped[Exercise] = relationship()


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("student_id", "lesson_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id"))
    status: Mapped[str] = mapped_column(
        String(15), default=ProgressStatus.STARTED.value
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
