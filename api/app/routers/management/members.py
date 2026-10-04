"""Management router — members."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.errors import not_found_error
from app.core.tenant import (
    TenantContext,
    require_members_read,
    require_members_write,
)
from app.models.gym import GymMembershipModel
from app.models.user import UserModel
from app.models.workout import (
    WorkoutSessionModel,
)
from app.routers.management.schemas import MemberListResponse, MemberResponse, MemberUpdateRequest

router = APIRouter()


# ── Member Endpoints ──


@router.get(
    "/management/gyms/{gym_id}/members",
    response_model=MemberListResponse,
)
async def list_members(
    gym_id: str,
    role: str | None = Query(None, description="Filter by role"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    tenant_ctx: TenantContext = Depends(require_members_read),
    session: AsyncSession = Depends(get_session),
):
    """List all members of the specified gym with optional filters."""
    if gym_id != tenant_ctx.gym_id:
        raise HTTPException(status_code=403, detail="Gym ID mismatch")

    base_query = (
        select(GymMembershipModel, UserModel.name, UserModel.email)
        .join(UserModel, GymMembershipModel.user_id == UserModel.id)
        .where(GymMembershipModel.gym_id == gym_id)
    )

    if role:
        base_query = base_query.where(GymMembershipModel.role == role)

    total_result = await session.execute(select(func.count()).select_from(base_query.subquery()))
    total = int(total_result.scalar() or 0)

    offset = (page - 1) * page_size
    paged_query = base_query.order_by(GymMembershipModel.created_at.desc()).offset(offset).limit(page_size)
    result = await session.execute(paged_query)
    rows = result.all()

    user_ids = [m.user_id for m, _, _ in rows]
    stats_by_user: dict[str, tuple[int, datetime | None]] = {}
    if user_ids:
        stats_result = await session.execute(
            select(
                WorkoutSessionModel.user_id,
                func.count(WorkoutSessionModel.id),
                func.max(WorkoutSessionModel.started_at),
            )
            .where(WorkoutSessionModel.user_id.in_(user_ids))
            .group_by(WorkoutSessionModel.user_id)
        )
        stats_by_user = {row[0]: (int(row[1] or 0), row[2]) for row in stats_result.all()}

    members = []
    for m, name, email in rows:
        total_workouts, last_workout = stats_by_user.get(m.user_id, (0, None))

        members.append(
            MemberResponse(
                id=m.id,
                user_id=m.user_id,
                user_name=name or "Unknown",
                email=email,
                role=m.role,
                is_active=m.is_active,
                total_workouts=total_workouts,
                last_workout_at=last_workout.isoformat() if last_workout else None,
                created_at=m.created_at.isoformat(),
            )
        )

    total_pages = max(1, (total + page_size - 1) // page_size)
    return MemberListResponse(
        members=members,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.patch(
    "/management/gyms/{gym_id}/members/{membership_id}",
    response_model=MemberResponse,
)
async def update_member(
    gym_id: str,
    membership_id: str,
    body: MemberUpdateRequest,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Update a gym member's role or active status."""
    if gym_id != tenant_ctx.gym_id:
        raise HTTPException(status_code=403, detail="Gym ID mismatch")

    result = await session.execute(
        select(GymMembershipModel).where(
            GymMembershipModel.id == membership_id,
            GymMembershipModel.gym_id == gym_id,
        )
    )
    membership = result.scalar_one_or_none()
    if not membership:
        raise not_found_error("Membership")

    if body.role is not None:
        membership.role = body.role
    if body.is_active is not None:
        membership.is_active = body.is_active
    membership.updated_at = datetime.utcnow()

    await session.commit()
    await session.refresh(membership)

    user_result = await session.execute(
        select(UserModel.name, UserModel.email).where(UserModel.id == membership.user_id)
    )
    user_row = user_result.one()

    return MemberResponse(
        id=membership.id,
        user_id=membership.user_id,
        user_name=user_row.name or "Unknown",
        email=user_row.email,
        role=membership.role,
        is_active=membership.is_active,
        created_at=membership.created_at.isoformat(),
    )
