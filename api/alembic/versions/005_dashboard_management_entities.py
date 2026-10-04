"""create dashboard management entities tables

Revision ID: 005_dashboard_mgmt
Revises: 004_sprint7_templates
Create Date: 2026-04-10
"""

import sqlalchemy as sa

from alembic import op

revision = "005_dashboard_mgmt"
down_revision = "004_sprint7_templates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("gym_settings"):
        op.create_table(
            "gym_settings",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("gym_id", sa.String(), nullable=False),
            sa.Column("unit_system", sa.String(length=10), nullable=False, server_default="kg"),
            sa.Column("language", sa.String(length=10), nullable=False, server_default="pt"),
            sa.Column("notifications_enabled", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("gym_id", name="uq_gym_settings_gym_id"),
        )
        op.create_index(op.f("ix_gym_settings_gym_id"), "gym_settings", ["gym_id"], unique=False)

    if not inspector.has_table("gym_achievements"):
        op.create_table(
            "gym_achievements",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("gym_id", sa.String(), nullable=False),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("xp_reward", sa.Integer(), nullable=False, server_default="50"),
            sa.Column("category", sa.String(length=50), nullable=False, server_default="general"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_gym_achievements_gym_id"), "gym_achievements", ["gym_id"], unique=False)
        op.create_index(op.f("ix_gym_achievements_category"), "gym_achievements", ["category"], unique=False)
        op.create_index(op.f("ix_gym_achievements_is_active"), "gym_achievements", ["is_active"], unique=False)

    if not inspector.has_table("gym_xp_rules"):
        op.create_table(
            "gym_xp_rules",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("gym_id", sa.String(), nullable=False),
            sa.Column("rule_key", sa.String(length=100), nullable=False),
            sa.Column("value", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("gym_id", "rule_key", name="uq_gym_xp_rules_gym_rule"),
        )
        op.create_index(op.f("ix_gym_xp_rules_gym_id"), "gym_xp_rules", ["gym_id"], unique=False)
        op.create_index(op.f("ix_gym_xp_rules_rule_key"), "gym_xp_rules", ["rule_key"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("gym_xp_rules"):
        op.drop_table("gym_xp_rules")
    if inspector.has_table("gym_achievements"):
        op.drop_table("gym_achievements")
    if inspector.has_table("gym_settings"):
        op.drop_table("gym_settings")
