"""Add branding asset columns to gym_brandings

Revision ID: 010_add_branding_assets
Revises: 009_add_yearly_goal_body_weight
Create Date: 2026-04-11 12:00:00.000000

Adds columns for dashboard logos, app icons, favicon, and versioning
to support full white-label visual identity management.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "010_add_branding_assets"
down_revision: Union[str, None] = "009_add_yearly_goal_body_weight"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Dashboard assets
    op.add_column("gym_brandings", sa.Column("dashboard_logo_url", sa.String(length=500), nullable=True))
    op.add_column("gym_brandings", sa.Column("dashboard_logo_2x_url", sa.String(length=500), nullable=True))
    op.add_column("gym_brandings", sa.Column("favicon_url", sa.String(length=500), nullable=True))

    # App assets
    op.add_column("gym_brandings", sa.Column("app_logo_url", sa.String(length=500), nullable=True))
    op.add_column("gym_brandings", sa.Column("app_logo_2x_url", sa.String(length=500), nullable=True))
    op.add_column("gym_brandings", sa.Column("app_icon_1024_url", sa.String(length=500), nullable=True))
    op.add_column("gym_brandings", sa.Column("app_icon_192_url", sa.String(length=500), nullable=True))
    op.add_column("gym_brandings", sa.Column("app_icon_512_url", sa.String(length=500), nullable=True))
    op.add_column("gym_brandings", sa.Column("app_adaptive_bg_url", sa.String(length=500), nullable=True))
    op.add_column("gym_brandings", sa.Column("app_adaptive_fg_url", sa.String(length=500), nullable=True))

    # Versioning
    op.add_column(
        "gym_brandings", sa.Column("brand_version", sa.String(length=20), nullable=False, server_default="v1")
    )


def downgrade() -> None:
    op.drop_column("gym_brandings", "brand_version")
    op.drop_column("gym_brandings", "app_adaptive_fg_url")
    op.drop_column("gym_brandings", "app_adaptive_bg_url")
    op.drop_column("gym_brandings", "app_icon_512_url")
    op.drop_column("gym_brandings", "app_icon_192_url")
    op.drop_column("gym_brandings", "app_icon_1024_url")
    op.drop_column("gym_brandings", "app_logo_2x_url")
    op.drop_column("gym_brandings", "app_logo_url")
    op.drop_column("gym_brandings", "favicon_url")
    op.drop_column("gym_brandings", "dashboard_logo_2x_url")
    op.drop_column("gym_brandings", "dashboard_logo_url")
