"""create workout_templates and workout_template_exercises tables

Revision ID: 004_sprint7_templates
Revises: 003_sprint4_privacy_audit
Create Date: 2026-04-10
"""

import sqlalchemy as sa

from alembic import op

revision = "004_sprint7_templates"
down_revision = "003_sprint4_privacy_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── workout_templates ──
    op.create_table(
        "workout_templates",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_public", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("use_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_workout_templates_user_id"), "workout_templates", ["user_id"], unique=False)

    # ── workout_template_exercises ──
    op.create_table(
        "workout_template_exercises",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("template_id", sa.String(), nullable=False),
        sa.Column("exercise_id", sa.String(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("default_weight", sa.Float(), nullable=True),
        sa.Column("default_reps", sa.Integer(), nullable=True),
        sa.Column("default_sets", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"]),
        sa.ForeignKeyConstraint(["template_id"], ["workout_templates.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_workout_template_exercises_template_id"), "workout_template_exercises", ["template_id"], unique=False
    )


def downgrade() -> None:
    op.drop_table("workout_template_exercises")
    op.drop_table("workout_templates")
