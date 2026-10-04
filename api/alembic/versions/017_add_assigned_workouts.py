"""add assigned_workouts tables

`API_PLAN.md` §8.3 (Professional-Managed Workouts) especifica
`POST /professionals/:id/workouts`, `GET /users/me/assigned-workouts` e
`PATCH /users/me/assigned-workouts/:id/progress`. Os três não existiam, e não
havia onde guardar uma prescrição: `workout_templates` é a ficha que a pessoa
monta para si, com um dono só.

Revision ID: 017_add_assigned_workouts
Revises: 016_add_data_exports
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "017_add_assigned_workouts"
down_revision: str | None = "016_add_data_exports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "assigned_workouts",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("professional_user_id", sa.String(), nullable=False),
        sa.Column("student_user_id", sa.String(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("notes", sa.String(length=2000), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="assigned"),
        sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("student_notes", sa.String(length=2000), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["professional_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_assigned_workouts_professional_user_id", "assigned_workouts", ["professional_user_id"])
    op.create_index("ix_assigned_workouts_student_user_id", "assigned_workouts", ["student_user_id"])
    op.create_index("ix_assigned_workouts_status", "assigned_workouts", ["status"])

    op.create_table(
        "assigned_workout_exercises",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("assigned_workout_id", sa.String(), nullable=False),
        sa.Column("exercise_id", sa.String(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("target_sets", sa.Integer(), nullable=True),
        sa.Column("target_reps", sa.Integer(), nullable=True),
        sa.Column("target_weight_kg", sa.Float(), nullable=True),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.ForeignKeyConstraint(["assigned_workout_id"], ["assigned_workouts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_assigned_workout_exercises_assigned_workout_id",
        "assigned_workout_exercises",
        ["assigned_workout_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_assigned_workout_exercises_assigned_workout_id", table_name="assigned_workout_exercises")
    op.drop_table("assigned_workout_exercises")
    op.drop_index("ix_assigned_workouts_status", table_name="assigned_workouts")
    op.drop_index("ix_assigned_workouts_student_user_id", table_name="assigned_workouts")
    op.drop_index("ix_assigned_workouts_professional_user_id", table_name="assigned_workouts")
    op.drop_table("assigned_workouts")
