"""dashboard admin v2 extensions: template images and exercise overrides

Revision ID: 008_dashboard_admin_v2_ext
Revises: 007_add_template_metadata
Create Date: 2026-04-10
"""

from alembic import op
import sqlalchemy as sa


revision = "008_dashboard_admin_v2_ext"
down_revision = "007_add_template_metadata"
branch_labels = None
depends_on = None


def _has_column(inspector: sa.Inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def _has_index(inspector: sa.Inspector, table_name: str, index_name: str) -> bool:
    return any(idx.get("name") == index_name for idx in inspector.get_indexes(table_name))


def _has_fk(inspector: sa.Inspector, table_name: str, constrained_columns: list[str]) -> bool:
    target = set(constrained_columns)
    for fk in inspector.get_foreign_keys(table_name):
        if set(fk.get("constrained_columns") or []) == target:
            return True
    return False


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("workout_templates"):
        if not _has_column(inspector, "workout_templates", "illustration_image"):
            op.add_column(
                "workout_templates",
                sa.Column("illustration_image", sa.String(length=400), nullable=True),
            )

    if inspector.has_table("community_templates"):
        if not _has_column(inspector, "community_templates", "illustration_image"):
            op.add_column(
                "community_templates",
                sa.Column("illustration_image", sa.String(length=400), nullable=True),
            )

    if inspector.has_table("exercises"):
        if not _has_column(inspector, "exercises", "gym_id"):
            op.add_column(
                "exercises",
                sa.Column("gym_id", sa.String(length=255), nullable=True),
            )
        if not _has_column(inspector, "exercises", "source_exercise_id"):
            op.add_column(
                "exercises",
                sa.Column("source_exercise_id", sa.String(length=255), nullable=True),
            )

        inspector = sa.inspect(bind)
        if not _has_index(inspector, "exercises", "ix_exercises_gym_id"):
            op.create_index("ix_exercises_gym_id", "exercises", ["gym_id"], unique=False)
        if not _has_index(inspector, "exercises", "ix_exercises_source_exercise_id"):
            op.create_index(
                "ix_exercises_source_exercise_id",
                "exercises",
                ["source_exercise_id"],
                unique=False,
            )

        inspector = sa.inspect(bind)
        if not _has_fk(inspector, "exercises", ["gym_id"]):
            op.create_foreign_key(
                "fk_exercises_gym_id_gyms",
                "exercises",
                "gyms",
                ["gym_id"],
                ["id"],
            )
        if not _has_fk(inspector, "exercises", ["source_exercise_id"]):
            op.create_foreign_key(
                "fk_exercises_source_exercise_id_exercises",
                "exercises",
                "exercises",
                ["source_exercise_id"],
                ["id"],
            )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("exercises"):
        fk_names = {
            tuple((fk.get("constrained_columns") or [])): fk.get("name")
            for fk in inspector.get_foreign_keys("exercises")
        }
        if ("source_exercise_id",) in fk_names and fk_names[("source_exercise_id",)]:
            op.drop_constraint(
                fk_names[("source_exercise_id",)],
                "exercises",
                type_="foreignkey",
            )
        if ("gym_id",) in fk_names and fk_names[("gym_id",)]:
            op.drop_constraint(
                fk_names[("gym_id",)],
                "exercises",
                type_="foreignkey",
            )

        inspector = sa.inspect(bind)
        if _has_index(inspector, "exercises", "ix_exercises_source_exercise_id"):
            op.drop_index("ix_exercises_source_exercise_id", table_name="exercises")
        if _has_index(inspector, "exercises", "ix_exercises_gym_id"):
            op.drop_index("ix_exercises_gym_id", table_name="exercises")

        inspector = sa.inspect(bind)
        if _has_column(inspector, "exercises", "source_exercise_id"):
            op.drop_column("exercises", "source_exercise_id")
        if _has_column(inspector, "exercises", "gym_id"):
            op.drop_column("exercises", "gym_id")

    if inspector.has_table("community_templates") and _has_column(
        inspector, "community_templates", "illustration_image"
    ):
        op.drop_column("community_templates", "illustration_image")

    inspector = sa.inspect(bind)
    if inspector.has_table("workout_templates") and _has_column(
        inspector, "workout_templates", "illustration_image"
    ):
        op.drop_column("workout_templates", "illustration_image")
