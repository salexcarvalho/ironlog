"""add governed template columns and normalize consultation statuses

Revision ID: 006_hybrid_tpl_ai_consults
Revises: 005_dashboard_mgmt
Create Date: 2026-04-10
"""

from alembic import op
import sqlalchemy as sa


revision = "006_hybrid_tpl_ai_consults"
down_revision = "005_dashboard_mgmt"
branch_labels = None
depends_on = None


def _has_column(inspector: sa.Inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def _has_index(inspector: sa.Inspector, table_name: str, index_name: str) -> bool:
    return any(idx.get("name") == index_name for idx in inspector.get_indexes(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("community_templates"):
        if not _has_column(inspector, "community_templates", "gym_id"):
            op.add_column("community_templates", sa.Column("gym_id", sa.String(), nullable=True))
        if not _has_column(inspector, "community_templates", "approval_status"):
            op.add_column(
                "community_templates",
                sa.Column("approval_status", sa.String(length=20), nullable=False, server_default="approved"),
            )
        if not _has_column(inspector, "community_templates", "approved_by_user_id"):
            op.add_column("community_templates", sa.Column("approved_by_user_id", sa.String(), nullable=True))
        if not _has_column(inspector, "community_templates", "approved_at"):
            op.add_column("community_templates", sa.Column("approved_at", sa.DateTime(), nullable=True))
        if not _has_column(inspector, "community_templates", "source"):
            op.add_column(
                "community_templates",
                sa.Column("source", sa.String(length=32), nullable=False, server_default="global"),
            )

        inspector = sa.inspect(bind)
        if not _has_index(inspector, "community_templates", "ix_community_templates_gym_id"):
            op.create_index("ix_community_templates_gym_id", "community_templates", ["gym_id"], unique=False)
        if not _has_index(inspector, "community_templates", "ix_community_templates_approval_status"):
            op.create_index(
                "ix_community_templates_approval_status",
                "community_templates",
                ["approval_status"],
                unique=False,
            )
        if not _has_index(inspector, "community_templates", "ix_community_templates_source"):
            op.create_index("ix_community_templates_source", "community_templates", ["source"], unique=False)

        op.execute(
            sa.text(
                "UPDATE community_templates "
                "SET approval_status = COALESCE(NULLIF(approval_status, ''), 'approved')"
            )
        )
        op.execute(
            sa.text(
                "UPDATE community_templates "
                "SET source = CASE "
                "WHEN source IS NULL OR source = '' THEN "
                "  CASE WHEN gym_id IS NULL THEN 'global' ELSE 'gym' END "
                "ELSE source END"
            )
        )

    if inspector.has_table("consultations"):
        op.execute(
            sa.text(
                "UPDATE consultations SET status = 'confirmed' "
                "WHERE status IN ('active', 'accepted', 'in_progress')"
            )
        )
        op.execute(
            sa.text(
                "UPDATE consultations SET status = 'pending' "
                "WHERE status IN ('requested', 'new')"
            )
        )
        op.execute(
            sa.text(
                "UPDATE consultations SET status = 'cancelled' "
                "WHERE status IN ('canceled', 'declined')"
            )
        )
        op.execute(
            sa.text(
                "UPDATE consultations SET status = 'completed' "
                "WHERE status IN ('done', 'closed')"
            )
        )


def downgrade() -> None:
    # Intentional no-op downgrade for safety in environments using SQLite.
    pass
