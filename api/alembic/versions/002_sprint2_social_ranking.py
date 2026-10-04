"""create social preferences, leaderboard snapshots, content reports tables

Revision ID: 002_sprint2_social_ranking
Revises: 001_sprint1_multi_tenant
Create Date: 2026-04-08
"""

import sqlalchemy as sa

from alembic import op

revision = "002_sprint2_social_ranking"
down_revision = "001_sprint1_multi_tenant"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── social_preferencess ──
    op.create_table(
        "social_preferencess",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("gym_id", sa.String(), nullable=False),
        sa.Column("ranking_opt_in", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("share_opt_in", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "gym_id", name="uq_social_prefs_user_gym"),
    )
    op.create_index(op.f("ix_social_preferencess_user_id"), "social_preferencess", ["user_id"], unique=False)
    op.create_index(op.f("ix_social_preferencess_gym_id"), "social_preferencess", ["gym_id"], unique=False)

    # ── leaderboard_snapshots ──
    op.create_table(
        "leaderboard_snapshots",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("gym_id", sa.String(), nullable=False),
        sa.Column("period", sa.String(length=20), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("user_name", sa.String(length=200), nullable=False),
        sa.Column("score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("volume_kg", sa.Float(), nullable=False, server_default="0"),
        sa.Column("session_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("snapshot_date", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("gym_id", "period", "user_id", "snapshot_date", name="uq_lb_snapshot"),
    )
    op.create_index(op.f("ix_leaderboard_snapshots_gym_id"), "leaderboard_snapshots", ["gym_id"], unique=False)
    op.create_index(op.f("ix_leaderboard_snapshots_period"), "leaderboard_snapshots", ["period"], unique=False)
    op.create_index(op.f("ix_leaderboard_snapshots_user_id"), "leaderboard_snapshots", ["user_id"], unique=False)

    # ── content_reports ──
    op.create_table(
        "content_reports",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("reporter_user_id", sa.String(), nullable=False),
        sa.Column("reported_user_id", sa.String(), nullable=False),
        sa.Column("gym_id", sa.String(), nullable=False),
        sa.Column("content_type", sa.String(length=50), nullable=False),
        sa.Column("content_id", sa.String(length=200), nullable=False),
        sa.Column("reason", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("resolved_by", sa.String(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.ForeignKeyConstraint(["reported_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["reporter_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_content_reports_reporter_user_id"), "content_reports", ["reporter_user_id"], unique=False)
    op.create_index(op.f("ix_content_reports_reported_user_id"), "content_reports", ["reported_user_id"], unique=False)
    op.create_index(op.f("ix_content_reports_gym_id"), "content_reports", ["gym_id"], unique=False)
    op.create_index(op.f("ix_content_reports_status"), "content_reports", ["status"], unique=False)


def downgrade() -> None:
    op.drop_table("content_reports")
    op.drop_table("leaderboard_snapshots")
    op.drop_table("social_preferencess")
