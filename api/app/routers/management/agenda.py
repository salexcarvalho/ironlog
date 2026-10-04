"""Management router — agenda."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.tenant import (
    TenantContext,
    require_consultations_read,
)
from app.models.consultation import ConsultationMessageModel, ConsultationModel
from app.models.gym import GymMembershipModel
from app.models.user import UserModel
from app.routers.management._common import _normalize_consultation_status

router = APIRouter()


# ── Agenda / Consultation Slots (S5) ──


class ConsultationSlotResponse(BaseModel):
    id: str
    professional_user_id: str
    professional_name: str
    gym_id: str
    starts_at: str
    duration_minutes: int
    status: str
    booked_by: str | None = None


class ConsultationSlotCreate(BaseModel):
    professional_user_id: str
    starts_at: str  # ISO format
    duration_minutes: int = 60


class ConsultationStatsResponse(BaseModel):
    total_slots: int
    booked_slots: int
    cancelled_slots: int
    no_show_rate: float
    upcoming_slots: int


@router.get("/management/consultations/slots")
async def list_slots(
    status_filter: str | None = Query(None),
    tenant_ctx: TenantContext = Depends(require_consultations_read),
    session: AsyncSession = Depends(get_session),
):
    """List consultation slots for the active gym.

    Uses `scheduled_at` as canonical datetime and keeps `starts_at` in response
    for dashboard compatibility.
    """

    query = select(ConsultationModel).where(
        ConsultationModel.professional_user_id.in_(
            select(GymMembershipModel.user_id).where(
                GymMembershipModel.gym_id == tenant_ctx.gym_id,
                GymMembershipModel.is_active == True,
            )
        )
    )

    if status_filter:
        normalized_filter = _normalize_consultation_status(status_filter)
        if normalized_filter == "confirmed":
            query = query.where(ConsultationModel.status.in_(["confirmed", "active"]))
        else:
            query = query.where(ConsultationModel.status == normalized_filter)

    query = query.order_by(ConsultationModel.scheduled_at.desc().nullslast()).limit(50)
    result = await session.execute(query)
    slots = result.scalars().all()

    items = []
    for s in slots:
        user_result = await session.execute(select(UserModel.name).where(UserModel.id == s.professional_user_id))
        prof_name = user_result.scalar_one_or_none() or "Unknown"
        items.append(
            ConsultationSlotResponse(
                id=s.id,
                professional_user_id=s.professional_user_id,
                professional_name=prof_name,
                gym_id=tenant_ctx.gym_id,
                starts_at=(s.scheduled_at or s.created_at).isoformat(),
                duration_minutes=60,
                status=_normalize_consultation_status(s.status),
                booked_by=s.client_user_id,
            )
        )

    return {"slots": items, "total": len(items)}


@router.get("/management/consultations/stats", response_model=ConsultationStatsResponse)
async def get_consultation_stats(
    tenant_ctx: TenantContext = Depends(require_consultations_read),
    session: AsyncSession = Depends(get_session),
):
    """Get consultation statistics: total, booked, cancelled, no-show rate."""

    now = datetime.utcnow()

    # Total slots for gym professionals
    total_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active == True,
                )
            )
        )
    )
    total_slots = total_result.scalar() or 0

    # Booked
    booked_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active == True,
                )
            ),
            ConsultationModel.status.in_(["confirmed", "active"]),
        )
    )
    booked_slots = booked_result.scalar() or 0

    # Cancelled
    cancelled_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active == True,
                )
            ),
            ConsultationModel.status == "cancelled",
        )
    )
    cancelled_slots = cancelled_result.scalar() or 0

    # No-show: past confirmed slots with no message activity.
    past_confirmed_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active == True,
                )
            ),
            ConsultationModel.status.in_(["confirmed", "active"]),
            ConsultationModel.scheduled_at.is_not(None),
            ConsultationModel.scheduled_at < now,
        )
    )
    past_confirmed = past_confirmed_result.scalar() or 0

    # Approximate no-show rate: confirmed but no messages

    no_show_result = await session.execute(
        select(func.count(func.distinct(ConsultationMessageModel.consultation_id))).where(
            ConsultationMessageModel.consultation_id.in_(
                select(ConsultationModel.id).where(
                    ConsultationModel.professional_user_id.in_(
                        select(GymMembershipModel.user_id).where(
                            GymMembershipModel.gym_id == tenant_ctx.gym_id,
                            GymMembershipModel.is_active == True,
                        )
                    ),
                    ConsultationModel.status.in_(["confirmed", "active"]),
                    ConsultationModel.scheduled_at.is_not(None),
                    ConsultationModel.scheduled_at < now,
                )
            )
        )
    )
    had_messages = no_show_result.scalar() or 0
    no_shows = max(past_confirmed - had_messages, 0)
    no_show_rate = no_shows / max(past_confirmed, 1)

    # Upcoming
    upcoming_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active == True,
                )
            ),
            ConsultationModel.scheduled_at.is_not(None),
            ConsultationModel.scheduled_at > now,
            ConsultationModel.status.in_(["pending", "confirmed", "active"]),
        )
    )
    upcoming_slots = upcoming_result.scalar() or 0

    return ConsultationStatsResponse(
        total_slots=total_slots,
        booked_slots=booked_slots,
        cancelled_slots=cancelled_slots,
        no_show_rate=round(no_show_rate, 3),
        upcoming_slots=upcoming_slots,
    )
