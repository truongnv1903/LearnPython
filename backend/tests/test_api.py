import json
import os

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

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import SessionLocal, app, bootstrap_database
from app.models import (
    ExampleType,
    Exercise,
    ExerciseType,
    Lesson,
    LessonExample,
    LessonSource,
    Level,
    PracticeAttempt,
    RetryPolicy,
    SourceType,
    Submission,
)
from app.sandbox import outputs_match, run_python


bootstrap_database()
client = TestClient(app)


def token(username="student01", password="TestStudent!2026"):
    response = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def auth(username="student01"):
    password = {
        "admin01": "TestAdmin!2026",
        "teacher01": "TestTeacher!2026",
    }.get(username, "TestStudent!2026")
    return {"Authorization": f"Bearer {token(username, password)}"}


def test_course_content_meets_all_minimum_counts():
    db = SessionLocal()
    try:
        assert db.scalar(select(func.count(Level.id))) == 5
        assert db.scalar(select(func.count(Lesson.id))) == 50
        assert db.scalar(select(func.count(LessonExample.id))) == 300
        assert db.scalar(select(func.count(Exercise.id))) == 400
        assert db.scalar(select(func.count(LessonSource.id))) == 100
        assert (
            db.scalar(
                select(func.count(Exercise.id)).where(
                    Exercise.exercise_type != ExerciseType.HOMEWORK.value
                )
            )
            == 350
        )
        assert (
            db.scalar(
                select(func.count(Exercise.id)).where(
                    Exercise.exercise_type == ExerciseType.HOMEWORK.value
                )
            )
            == 50
        )
        assert all(len(level.lessons) == 10 for level in db.scalars(select(Level)))
    finally:
        db.close()


def test_every_lesson_has_complete_metadata_and_content_structure():
    db = SessionLocal()
    try:
        required_example_types = {item.value for item in ExampleType}
        expected_exercises = {
            ExerciseType.BASIC.value: 3,
            ExerciseType.APPLICATION.value: 2,
            ExerciseType.DEBUGGING.value: 1,
            ExerciseType.CHALLENGE.value: 1,
            ExerciseType.HOMEWORK.value: 1,
        }
        for lesson in db.scalars(select(Lesson)).all():
            assert 3 <= len(lesson.objectives.splitlines()) <= 5
            assert 300 <= len(lesson.theory_content.split()) <= 700
            assert lesson.python_version == "3.12+"
            assert lesson.prerequisites
            assert lesson.estimated_duration
            assert lesson.teacher_approved
            examples = [item for item in lesson.examples if item.is_active]
            assert len(examples) >= 6
            assert required_example_types.issubset(
                {item.example_type for item in examples}
            )
            assert len({item.order_index for item in examples}) == len(examples)
            exercises = [item for item in lesson.exercises if item.is_active]
            counts = {
                kind: sum(item.exercise_type == kind for item in exercises)
                for kind in expected_exercises
            }
            assert counts == expected_exercises
            homework = [
                item
                for item in exercises
                if item.exercise_type == ExerciseType.HOMEWORK.value
            ][0]
            assert homework.retry_policy == RetryPolicy.SINGLE_SUBMISSION.value
            assert all(
                item.retry_policy == RetryPolicy.UNLIMITED.value
                for item in exercises
                if item is not homework
            )
            sources = [item for item in lesson.sources if item.is_active]
            assert len(sources) >= 2
            assert any(
                item.source_type == SourceType.OFFICIAL_DOCUMENTATION.value
                for item in sources
            )
            assert len({item.url for item in sources}) == len(sources)
            assert all(item.url.startswith("https://") for item in sources)
    finally:
        db.close()


def test_all_example_programs_execute_and_match_expected_output():
    db = SessionLocal()
    try:
        examples = db.scalars(
            select(LessonExample).where(LessonExample.is_active.is_(True))
        ).all()
        for example in examples:
            result = run_python(example.source_code, example.sample_input)
            assert result.exit_code == 0, (example.id, result.stderr)
            assert outputs_match(result.stdout, example.expected_output), example.id
    finally:
        db.close()


def test_student_can_open_first_lesson_of_every_level():
    headers = auth("student01")
    levels = client.get("/api/v1/levels").json()
    assert len(levels) == 5
    for level in levels:
        lessons = client.get(
            f"/api/v1/levels/{level['id']}/lessons", headers=headers
        ).json()
        assert len(lessons) == 10
        assert lessons[0]["is_unlocked"] is True
        response = client.get(
            f"/api/v1/lessons/{lessons[0]['id']}", headers=headers
        )
        assert response.status_code == 200
        detail = response.json()
        assert len(detail["examples"]) == 6
        assert len(detail["exercises"]) == 8
        assert len(detail["sources"]) == 2
        assert all(
            "check_status" not in source and "domain_approved" not in source
            for source in detail["sources"]
        )


def test_practice_is_repeatable_and_never_creates_submission():
    headers = auth("student01")
    first_level = client.get("/api/v1/levels").json()[0]
    first_lesson = client.get(
        f"/api/v1/levels/{first_level['id']}/lessons", headers=headers
    ).json()[0]
    detail = client.get(
        f"/api/v1/lessons/{first_lesson['id']}", headers=headers
    ).json()
    practice = next(
        item for item in detail["exercises"] if item["exercise_type"] != "HOMEWORK"
    )
    db = SessionLocal()
    exercise = db.get(Exercise, practice["id"])
    solution = exercise.solution_code
    sample_input = json.loads(exercise.sample_inputs)[0]
    db.close()
    for expected_attempt in (1, 2):
        response = client.post(
            f"/api/v1/student/exercises/{practice['id']}/run",
            headers=headers,
            json={"source_code": solution, "sample_input": sample_input},
        )
        assert response.status_code == 201
        assert response.json()["attempt_number"] == expected_attempt
        assert response.json()["passed"] is True
    db = SessionLocal()
    try:
        assert (
            db.scalar(
                select(func.count(PracticeAttempt.id)).where(
                    PracticeAttempt.exercise_id == practice["id"]
                )
            )
            == 2
        )
        assert db.scalar(select(func.count(Submission.id))) == 0
    finally:
        db.close()


def test_homework_is_single_submission_and_does_not_create_attempt():
    headers = auth("student02")
    first_level = client.get("/api/v1/levels").json()[0]
    lessons = client.get(
        f"/api/v1/levels/{first_level['id']}/lessons", headers=headers
    ).json()
    detail = client.get(
        f"/api/v1/lessons/{lessons[0]['id']}", headers=headers
    ).json()
    homework = next(
        item for item in detail["exercises"] if item["exercise_type"] == "HOMEWORK"
    )
    db = SessionLocal()
    exercise = db.get(Exercise, homework["id"])
    solution = exercise.solution_code
    db.close()
    run_response = client.post(
        f"/api/v1/student/exercises/{homework['id']}/run",
        headers=headers,
        json={"source_code": solution},
    )
    assert run_response.status_code == 409
    path = f"/api/v1/student/exercises/{homework['id']}/submit"
    assert (
        client.post(path, headers=headers, json={"source_code": solution}).status_code
        == 201
    )
    duplicate = client.post(path, headers=headers, json={"source_code": solution})
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["code"] == "HOMEWORK_ALREADY_SUBMITTED"
    forbidden_fields = client.post(
        path,
        headers=auth("student01"),
        json={"source_code": solution, "score": 10},
    )
    assert forbidden_fields.status_code == 422
    db = SessionLocal()
    try:
        assert (
            db.scalar(
                select(func.count(PracticeAttempt.id)).where(
                    PracticeAttempt.exercise_id == homework["id"]
                )
            )
            == 0
        )
    finally:
        db.close()
    refreshed = client.get(
        f"/api/v1/levels/{first_level['id']}/lessons", headers=headers
    ).json()
    assert refreshed[1]["is_unlocked"] is True


def test_teacher_content_validation_and_role_protection():
    student_headers = auth("student01")
    assert (
        client.get("/api/v1/teacher/content-validation", headers=student_headers).status_code
        == 403
    )
    validation = client.get(
        "/api/v1/teacher/content-validation", headers=auth("teacher01")
    )
    assert validation.status_code == 200
    data = validation.json()
    assert data["lessons"] == 50
    assert data["examples"] == 300
    assert data["practice_exercises"] == 350
    assert data["homework"] == 50
    assert data["sources"] == 100
    assert data["invalid_lessons"] == []


def test_teacher_can_manage_sources_with_soft_delete():
    teacher_headers = auth("teacher01")
    student_headers = auth("student01")
    first_level = client.get("/api/v1/levels").json()[0]
    first_lesson = client.get(
        f"/api/v1/levels/{first_level['id']}/lessons", headers=teacher_headers
    ).json()[0]
    created = client.post(
        f"/api/v1/teacher/lessons/{first_lesson['id']}/sources",
        headers=teacher_headers,
        json={
            "title": "Built-in Functions",
            "publisher": "Python Software Foundation",
            "author": "Python Documentation Authors",
            "url": "https://docs.python.org/3/library/functions.html",
            "source_type": "OFFICIAL_DOCUMENTATION",
            "python_version": "3.12+",
            "license": "Python Software Foundation License Version 2",
            "is_primary_source": False,
            "domain_approved": True,
        },
    )
    assert created.status_code == 201
    source_id = created.json()["id"]
    patched = client.patch(
        f"/api/v1/teacher/sources/{source_id}",
        headers=teacher_headers,
        json={"title": "Python Built-in Functions"},
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Python Built-in Functions"
    deleted = client.delete(
        f"/api/v1/teacher/sources/{source_id}", headers=teacher_headers
    )
    assert deleted.status_code == 200
    public_sources = client.get(
        f"/api/v1/lessons/{first_lesson['id']}/sources",
        headers=student_headers,
    ).json()
    assert all(item["id"] != source_id for item in public_sources)
