"""Structured sources, examples, exercises and practice attempts.

Revision ID: 0002_structured_course_content
Revises: 0001_initial
Create Date: 2026-07-24
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_structured_course_content"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.rename_table("submissions", "legacy_submissions")
    with op.batch_alter_table("lessons") as batch:
        batch.add_column(sa.Column("prerequisites", sa.Text(), nullable=False, server_default="Không có"))
        batch.add_column(sa.Column("lesson_summary", sa.Text(), nullable=False, server_default=""))
        batch.add_column(sa.Column("python_version", sa.String(20), nullable=False, server_default="3.12+"))
        batch.add_column(sa.Column("estimated_duration", sa.String(80), nullable=False, server_default="60 phút"))
        batch.add_column(sa.Column("difficulty", sa.String(20), nullable=False, server_default="CƠ BẢN"))
        batch.add_column(sa.Column("content_status", sa.String(20), nullable=False, server_default="DRAFT"))
        batch.add_column(sa.Column("content_version", sa.String(30), nullable=False, server_default="1"))
        batch.add_column(sa.Column("updated_at", sa.DateTime(timezone=True)))
        batch.add_column(sa.Column("teacher_approved", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(
            sa.Column(
                "approved_by",
                sa.Integer(),
                sa.ForeignKey("users.id", name="fk_lessons_approved_by"),
            )
        )
        batch.add_column(sa.Column("approved_at", sa.DateTime(timezone=True)))
        batch.add_column(sa.Column("published_at", sa.DateTime(timezone=True)))
        batch.drop_column("example_code")
        batch.drop_column("example_output")

    op.create_table(
        "lesson_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lesson_id", sa.Integer(), sa.ForeignKey("lessons.id"), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("publisher", sa.String(160), nullable=False),
        sa.Column("author", sa.String(160)),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("source_type", sa.String(40), nullable=False),
        sa.Column("python_version", sa.String(20), nullable=False),
        sa.Column("license", sa.String(160)),
        sa.Column("accessed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_checked_at", sa.DateTime(timezone=True)),
        sa.Column("is_primary_source", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("domain_approved", sa.Boolean(), nullable=False),
        sa.Column("check_status", sa.String(30), nullable=False),
        sa.UniqueConstraint("lesson_id", "url"),
    )
    op.create_table(
        "lesson_examples",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lesson_id", sa.Integer(), sa.ForeignKey("lessons.id"), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("example_type", sa.String(30), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("situation", sa.Text(), nullable=False),
        sa.Column("source_code", sa.Text(), nullable=False),
        sa.Column("sample_input", sa.Text(), nullable=False),
        sa.Column("expected_output", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("concepts", sa.Text(), nullable=False),
        sa.Column("extension_question", sa.Text(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("lesson_id", "order_index"),
    )
    op.create_table(
        "exercises",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lesson_id", sa.Integer(), sa.ForeignKey("lessons.id"), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("exercise_type", sa.String(30), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("input_description", sa.Text(), nullable=False),
        sa.Column("output_description", sa.Text(), nullable=False),
        sa.Column("constraints", sa.Text(), nullable=False),
        sa.Column("sample_inputs", sa.Text(), nullable=False),
        sa.Column("sample_outputs", sa.Text(), nullable=False),
        sa.Column("starter_code", sa.Text(), nullable=False),
        sa.Column("hints", sa.Text(), nullable=False),
        sa.Column("solution_code", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("grading_criteria", sa.Text(), nullable=False),
        sa.Column("assessed_concepts", sa.Text(), nullable=False),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("max_score", sa.Float(), nullable=False),
        sa.Column("retry_policy", sa.String(30), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("is_required", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("lesson_id", "order_index"),
        sa.CheckConstraint(
            "(exercise_type = 'HOMEWORK' AND retry_policy = 'SINGLE_SUBMISSION') "
            "OR (exercise_type != 'HOMEWORK' AND retry_policy = 'UNLIMITED')",
            name="ck_exercise_retry_policy",
        ),
    )
    op.create_index(
        "uq_active_homework_per_lesson",
        "exercises",
        ["lesson_id"],
        unique=True,
        sqlite_where=sa.text("exercise_type = 'HOMEWORK' AND is_active = 1"),
        postgresql_where=sa.text("exercise_type = 'HOMEWORK' AND is_active = true"),
    )
    op.create_table(
        "practice_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("exercise_id", sa.Integer(), sa.ForeignKey("exercises.id"), nullable=False),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("source_code", sa.Text(), nullable=False),
        sa.Column("result", sa.Text(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("execution_time_ms", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("exercise_id", "student_id", "attempt_number"),
    )
    op.create_table(
        "submissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("exercise_id", sa.Integer(), sa.ForeignKey("exercises.id"), nullable=False),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("source_code", sa.Text(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(15), nullable=False),
        sa.Column("score", sa.Float()),
        sa.Column("teacher_comment", sa.Text()),
        sa.Column("graded_by", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("graded_at", sa.DateTime(timezone=True)),
        sa.Column("is_grade_locked", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("exercise_id", "student_id", name="uq_student_homework_submission"),
    )


def downgrade():
    op.drop_table("submissions")
    op.drop_table("practice_attempts")
    op.drop_index("uq_active_homework_per_lesson", table_name="exercises")
    op.drop_table("exercises")
    op.drop_table("lesson_examples")
    op.drop_table("lesson_sources")
    with op.batch_alter_table("lessons") as batch:
        batch.add_column(sa.Column("example_code", sa.Text(), nullable=False, server_default=""))
        batch.add_column(sa.Column("example_output", sa.Text(), nullable=False, server_default=""))
        for name in (
            "published_at",
            "approved_at",
            "approved_by",
            "teacher_approved",
            "updated_at",
            "content_status",
            "content_version",
            "difficulty",
            "estimated_duration",
            "python_version",
            "lesson_summary",
            "prerequisites",
        ):
            batch.drop_column(name)
    op.rename_table("legacy_submissions", "submissions")
