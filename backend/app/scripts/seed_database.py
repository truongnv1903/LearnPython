"""Install or update the reviewed curriculum after Alembic migrations finish."""

from __future__ import annotations

from sqlalchemy import func, select

from app.main import SessionLocal, seed, verify_database_ready
from app.models import Exercise, Lesson, LessonExample, LessonSource, Level


def main() -> None:
    verify_database_ready()
    seed()
    with SessionLocal() as db:
        counts = {
            "levels": db.scalar(select(func.count(Level.id))) or 0,
            "lessons": db.scalar(select(func.count(Lesson.id))) or 0,
            "examples": db.scalar(select(func.count(LessonExample.id))) or 0,
            "exercises": db.scalar(select(func.count(Exercise.id))) or 0,
            "sources": db.scalar(select(func.count(LessonSource.id))) or 0,
        }
    expected = {
        "levels": 5,
        "lessons": 50,
        "examples": 300,
        "exercises": 400,
        "sources": 100,
    }
    if counts != expected:
        raise RuntimeError(
            f"Seed không đạt số lượng nội dung yêu cầu: {counts}; cần {expected}."
        )
    print(
        "Seed hoàn tất: "
        + ", ".join(f"{name}={value}" for name, value in counts.items())
    )


if __name__ == "__main__":
    main()
