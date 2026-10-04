"""create privacy_requests and audit_logs tables (LGPD)

Revision ID: 003_sprint4_privacy_audit
Revises: 002_sprint2_social_ranking
Create Date: 2026-04-09
"""

import sqlalchemy as sa

from alembic import op

revision = "003_sprint4_privacy_audit"
down_revision = "002_sprint2_social_ranking"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── privacy_requests ──
    op.create_table(
        "privacy_requests",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("gym_id", sa.String(), nullable=True),
        sa.Column("request_type", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("data_payload", sa.Text(), nullable=True),
        sa.Column("sla_due_at", sa.DateTime(), nullable=False),
        sa.Column("processed_by", sa.String(), nullable=True),
        sa.Column("processed_at", sa.DateTime(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_privacy_requests_user_id"), "privacy_requests", ["user_id"], unique=False)
    op.create_index(op.f("ix_privacy_requests_gym_id"), "privacy_requests", ["gym_id"], unique=False)
    op.create_index(op.f("ix_privacy_requests_request_type"), "privacy_requests", ["request_type"], unique=False)
    op.create_index(op.f("ix_privacy_requests_status"), "privacy_requests", ["status"], unique=False)

    # ── audit_logs ──
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("actor_user_id", sa.String(), nullable=True),
        sa.Column("gym_id", sa.String(), nullable=True),
        sa.Column("resource_type", sa.String(length=50), nullable=False),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("resource_id", sa.String(length=200), nullable=True),
        sa.Column("payload", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("user_agent", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_audit_logs_actor_user_id"), "audit_logs", ["actor_user_id"], unique=False)
    op.create_index(op.f("ix_audit_logs_gym_id"), "audit_logs", ["gym_id"], unique=False)
    op.create_index(op.f("ix_audit_logs_resource_type"), "audit_logs", ["resource_type"], unique=False)
    op.create_index(op.f("ix_audit_logs_action"), "audit_logs", ["action"], unique=False)


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("privacy_requests")
