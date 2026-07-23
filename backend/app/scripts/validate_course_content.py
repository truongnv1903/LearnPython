"""Print a database-derived course acceptance report."""

from __future__ import annotations

from collections import Counter, defaultdict
import json
from urllib.parse import urlparse

from sqlalchemy import func, select

from app.main import SessionLocal, _lesson_validation_issues
from app.models import (
    Exercise,
    ExerciseType,
    Lesson,
    LessonExample,
    LessonSource,
    Level,
)
from app.sandbox import outputs_match, run_python


def _duplicates(rows, field: str) -> dict[str, list[int]]:
    grouped: defaultdict[str, list[int]] = defaultdict(list)
    for row in rows:
        normalized = " ".join(str(getattr(row, field)).lower().split())
        grouped[normalized].append(row.id)
    return {key: ids for key, ids in grouped.items() if key and len(ids) > 1}


def main() -> int:
    db = SessionLocal()
    try:
        lessons = db.scalars(
            select(Lesson).join(Level).order_by(Level.order_index, Lesson.lesson_number)
        ).all()
        examples = db.scalars(
            select(LessonExample).where(LessonExample.is_active.is_(True))
        ).all()
        exercises = db.scalars(
            select(Exercise).where(Exercise.is_active.is_(True))
        ).all()
        sources = db.scalars(
            select(LessonSource).where(LessonSource.is_active.is_(True))
        ).all()
        invalid = [
            {"lesson_id": lesson.id, "title": lesson.title, "issues": issues}
            for lesson in lessons
            if (issues := _lesson_validation_issues(db, lesson))
        ]
        failed_examples = []
        for example in examples:
            result = run_python(example.source_code, example.sample_input)
            if result.exit_code != 0 or not outputs_match(
                result.stdout, example.expected_output
            ):
                failed_examples.append(
                    {
                        "example_id": example.id,
                        "exit_code": result.exit_code,
                        "stderr": result.stderr,
                    }
                )
        domains = sorted(
            {urlparse(source.url).hostname for source in sources}
        )
        report = {
            "levels": db.scalar(select(func.count(Level.id))) or 0,
            "lessons": len(lessons),
            "references": len(sources),
            "examples": len(examples),
            "practice_exercises": sum(
                item.exercise_type != ExerciseType.HOMEWORK.value
                for item in exercises
            ),
            "homework_assignments": sum(
                item.exercise_type == ExerciseType.HOMEWORK.value
                for item in exercises
            ),
            "total_exercises": len(exercises),
            "source_domains": domains,
            "source_check_status": dict(
                Counter(source.check_status for source in sources)
            ),
            "invalid_lessons": invalid,
            "failed_examples": failed_examples,
            "exact_duplicate_report": {
                "lesson_theory": _duplicates(lessons, "theory_content"),
                "example_code": _duplicates(examples, "source_code"),
                "exercise_description": _duplicates(exercises, "description"),
            },
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1 if invalid or failed_examples else 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
