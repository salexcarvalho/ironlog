"""Helpers shared by several management routers."""

import re

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenant import (
    TenantContext,
)
from app.models.gym import GymMembershipModel

CANONICAL_CONSULTATION_STATUSES = {"pending", "confirmed", "completed", "cancelled"}


def _normalize_consultation_status(status_value: str | None) -> str:
    status = (status_value or "").strip().lower()
    if status in {"active", "accepted", "in_progress"}:
        return "confirmed"
    if status in {"requested", "new"}:
        return "pending"
    if status in {"done", "closed"}:
        return "completed"
    if status in {"canceled", "declined"}:
        return "cancelled"
    return status if status in CANONICAL_CONSULTATION_STATUSES else "pending"


async def _get_gym_user_ids(tenant_ctx: TenantContext, session: AsyncSession) -> list[str]:
    result = await session.execute(
        select(GymMembershipModel.user_id).where(
            and_(
                GymMembershipModel.gym_id == tenant_ctx.gym_id,
                GymMembershipModel.is_active == True,
            )
        )
    )
    return [row[0] for row in result.all()]


LEADERBOARD_CAP_KG = 50_000  # Volume cap to prevent score distortion


HEX_COLOR_REGEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
