"""Account management RBAC, teacher scope, and audit trail.

Revision ID: 0003_account_management_rbac
Revises: 0002_structured_course_content
Create Date: 2026-07-28
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_account_management_rbac"
down_revision = "0002_structured_course_content"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("phone", sa.String(30), nullable=True))
    op.add_column("users", sa.Column("avatar_url", sa.String(500), nullable=True))
    op.add_column(
        "users",
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "token_version",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )
    op.add_column(
        "users",
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column(
            "last_password_changed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.execute(
        sa.text(
            "UPDATE users SET updated_at = created_at "
            "WHERE updated_at IS NULL"
        )
    )
    with op.batch_alter_table("users") as batch:
        batch.alter_column(
            "updated_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        )
    op.create_index("uq_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])
    op.create_index("ix_users_is_active", "users", ["is_active"])
    op.create_index("ix_users_deleted_at", "users", ["deleted_at"])

    op.create_table(
        "teacher_student_assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "teacher_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("class_name", sa.String(80), nullable=True),
        sa.Column(
            "created_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "teacher_id != student_id",
            name="ck_teacher_student_not_same_user",
        ),
        sa.UniqueConstraint(
            "student_id",
            name="uq_student_single_manager",
        ),
        sa.UniqueConstraint(
            "teacher_id",
            "student_id",
            name="uq_teacher_student_assignment",
        ),
    )
    op.create_index(
        "ix_teacher_student_assignments_teacher_id",
        "teacher_student_assignments",
        ["teacher_id"],
    )
    op.create_index(
        "ix_teacher_student_assignments_student_id",
        "teacher_student_assignments",
        ["student_id"],
    )
    op.create_index(
        "ix_teacher_student_assignments_class_name",
        "teacher_student_assignments",
        ["class_name"],
    )

    op.create_table(
        "account_audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "actor_user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "target_user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("before_data", sa.Text(), nullable=True),
        sa.Column("after_data", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.Column("request_id", sa.String(80), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index(
        "ix_account_audit_logs_actor",
        "account_audit_logs",
        ["actor_user_id"],
    )
    op.create_index(
        "ix_account_audit_logs_target",
        "account_audit_logs",
        ["target_user_id"],
    )
    op.create_index(
        "ix_account_audit_logs_created_at",
        "account_audit_logs",
        ["created_at"],
    )


def downgrade():
    op.drop_index(
        "ix_account_audit_logs_created_at",
        table_name="account_audit_logs",
    )
    op.drop_index(
        "ix_account_audit_logs_target",
        table_name="account_audit_logs",
    )
    op.drop_index(
        "ix_account_audit_logs_actor",
        table_name="account_audit_logs",
    )
    op.drop_table("account_audit_logs")

    op.drop_index(
        "ix_teacher_student_assignments_class_name",
        table_name="teacher_student_assignments",
    )
    op.drop_index(
        "ix_teacher_student_assignments_student_id",
        table_name="teacher_student_assignments",
    )
    op.drop_index(
        "ix_teacher_student_assignments_teacher_id",
        table_name="teacher_student_assignments",
    )
    op.drop_table("teacher_student_assignments")

    op.drop_index("ix_users_deleted_at", table_name="users")
    op.drop_index("ix_users_is_active", table_name="users")
    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("uq_users_email", table_name="users")
    op.drop_column("users", "updated_at")
    op.drop_column("users", "last_password_changed_at")
    op.drop_column("users", "deleted_at")
    op.drop_column("users", "token_version")
    op.drop_column("users", "must_change_password")
    op.drop_column("users", "avatar_url")
    op.drop_column("users", "phone")
