"""add category and intensity metadata to workout templates

Revision ID: 007_add_template_metadata
Revises: c4d04a4053cb
Create Date: 2026-04-10
"""

from alembic import op
import sqlalchemy as sa


revision = "007_add_template_metadata"
down_revision = "c4d04a4053cb"
branch_labels = None
depends_on = None


def _has_column(inspector: sa.Inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def _has_index(inspector: sa.Inspector, table_name: str, index_name: str) -> bool:
    return any(idx.get("name") == index_name for idx in inspector.get_indexes(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("workout_templates"):
        return

    if not _has_column(inspector, "workout_templates", "category"):
        op.add_column(
            "workout_templates",
            sa.Column("category", sa.String(length=40), nullable=False, server_default="Hipertrofia"),
        )
    if not _has_column(inspector, "workout_templates", "intensity"):
        op.add_column(
            "workout_templates",
            sa.Column("intensity", sa.String(length=20), nullable=False, server_default="Intermediário"),
        )

    op.execute(
        sa.text(
            "UPDATE workout_templates "
            "SET category = COALESCE(NULLIF(category, ''), 'Hipertrofia')"
        )
    )
    op.execute(
        sa.text(
            "UPDATE workout_templates "
            "SET intensity = COALESCE(NULLIF(intensity, ''), 'Intermediário')"
        )
    )

    inspector = sa.inspect(bind)
    if not _has_index(inspector, "workout_templates", "ix_workout_templates_category"):
        op.create_index(
            "ix_workout_templates_category",
            "workout_templates",
            ["category"],
            unique=False,
        )
    if not _has_index(inspector, "workout_templates", "ix_workout_templates_intensity"):
        op.create_index(
            "ix_workout_templates_intensity",
            "workout_templates",
            ["intensity"],
            unique=False,
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("workout_templates"):
        return

    if _has_index(inspector, "workout_templates", "ix_workout_templates_category"):
        op.drop_index("ix_workout_templates_category", table_name="workout_templates")
    if _has_index(inspector, "workout_templates", "ix_workout_templates_intensity"):
        op.drop_index("ix_workout_templates_intensity", table_name="workout_templates")

    inspector = sa.inspect(bind)
    if _has_column(inspector, "workout_templates", "category"):
        op.drop_column("workout_templates", "category")
    if _has_column(inspector, "workout_templates", "intensity"):
        op.drop_column("workout_templates", "intensity")
