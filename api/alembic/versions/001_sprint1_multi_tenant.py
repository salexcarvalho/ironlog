"""create gyms, gym_memberships, permissions tables

Revision ID: 001_sprint1_multi_tenant
Revises:
Create Date: 2026-04-08
"""

import sqlalchemy as sa

from alembic import op

revision = "001_sprint1_multi_tenant"
down_revision: str | None = "000_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── gyms ──
    op.create_table(
        "gyms",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_gyms_slug"), "gyms", ["slug"], unique=True)
    op.create_index(op.f("ix_gyms_status"), "gyms", ["status"], unique=False)

    # ── gym_memberships ──
    op.create_table(
        "gym_memberships",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("gym_id", sa.String(), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_gym_memberships_user_id"), "gym_memberships", ["user_id"], unique=False)
    op.create_index(op.f("ix_gym_memberships_gym_id"), "gym_memberships", ["gym_id"], unique=False)
    op.create_index(op.f("ix_gym_memberships_role"), "gym_memberships", ["role"], unique=False)

    # ── permissions ──
    op.create_table(
        "permissions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column("resource", sa.String(length=100), nullable=False),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("role", "resource", "action", name="uq_permission_role_resource_action"),
    )
    op.create_index(op.f("ix_permissions_role"), "permissions", ["role"], unique=False)
    op.create_index(op.f("ix_permissions_resource"), "permissions", ["resource"], unique=False)
    op.create_index(op.f("ix_permissions_action"), "permissions", ["action"], unique=False)


def downgrade() -> None:
    op.drop_table("permissions")
    op.drop_table("gym_memberships")
    op.drop_table("gyms")
