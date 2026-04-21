"""IronLog API — Referral program router."""

import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.models.referral import ReferralClaimModel, ReferralCodeModel
from app.models.user import UserModel

router = APIRouter()

REFERRAL_REWARD_DAYS = 7


class RedeemReferralRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=24)


async def _generate_unique_code(session: AsyncSession) -> str:
    """Generate a unique referral code."""
    for _ in range(10):
        candidate = f"IRON{uuid.uuid4().hex[:6]}".upper()
        exists = await session.execute(
            select(ReferralCodeModel.id).where(ReferralCodeModel.code == candidate)
        )
        if exists.scalar_one_or_none() is None:
            return candidate
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Could not generate referral code",
    )


async def _get_or_create_user_code(
    user_id: str,
    session: AsyncSession,
) -> ReferralCodeModel:
    code_result = await session.execute(
        select(ReferralCodeModel).where(ReferralCodeModel.user_id == user_id)
    )
    code = code_result.scalar_one_or_none()
    if code is not None:
        return code

    code = ReferralCodeModel(
        id=f"rfc_{uuid.uuid4().hex[:12]}",
        user_id=user_id,
        code=await _generate_unique_code(session),
    )
    session.add(code)
    await session.flush()
    return code


def _apply_premium_reward(user: UserModel, reward_days: int) -> None:
    now = utc_now_naive()
    base = user.premium_expires_at if user.premium_expires_at and user.premium_expires_at > now else now
    user.premium_expires_at = base + timedelta(days=reward_days)
    user.is_premium = True
    user.updated_at = now


@router.get("/referrals/me")
async def get_referral_dashboard(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get current user's referral dashboard."""
    code = await _get_or_create_user_code(user.id, session)
    await session.commit()

    claims_count_result = await session.execute(
        select(func.count(ReferralClaimModel.id)).where(
            ReferralClaimModel.referrer_user_id == user.id,
            ReferralClaimModel.status == "completed",
        )
    )
    claims_count = int(claims_count_result.scalar() or 0)

    reward_days_result = await session.execute(
        select(func.coalesce(func.sum(ReferralClaimModel.reward_days), 0)).where(
            ReferralClaimModel.referrer_user_id == user.id,
            ReferralClaimModel.status == "completed",
        )
    )
    total_reward_days = int(reward_days_result.scalar() or 0)

    return {
        "success": True,
        "data": {
            "referral_code": code.code,
            "referral_link": f"ironlog://referral?code={code.code}",
            "reward_days_per_referral": REFERRAL_REWARD_DAYS,
            "completed_referrals": claims_count,
            "total_reward_days": total_reward_days,
        },
    }


@router.post("/referrals/redeem")
async def redeem_referral(
    data: RedeemReferralRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Redeem a referral code and grant premium days."""
    code_value = data.code.strip().upper()
    if not code_value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Referral code is required",
        )

    code_result = await session.execute(
        select(ReferralCodeModel).where(ReferralCodeModel.code == code_value)
    )
    code = code_result.scalar_one_or_none()
    if code is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Referral code not found",
        )

    if code.user_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot redeem your own referral code",
        )

    existing_claim = await session.execute(
        select(ReferralClaimModel).where(ReferralClaimModel.referred_user_id == user.id)
    )
    if existing_claim.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Referral already redeemed for this account",
        )

    referrer_result = await session.execute(
        select(UserModel).where(UserModel.id == code.user_id)
    )
    referrer = referrer_result.scalar_one_or_none()
    if referrer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Referral owner not found",
        )

    claim = ReferralClaimModel(
        id=f"rcl_{uuid.uuid4().hex[:12]}",
        referral_code_id=code.id,
        referrer_user_id=referrer.id,
        referred_user_id=user.id,
        reward_days=REFERRAL_REWARD_DAYS,
        status="completed",
    )
    session.add(claim)

    _apply_premium_reward(referrer, REFERRAL_REWARD_DAYS)
    _apply_premium_reward(user, REFERRAL_REWARD_DAYS)

    await session.commit()
    await session.refresh(user)

    return {
        "success": True,
        "data": {
            "reward_days": REFERRAL_REWARD_DAYS,
            "redeemed_code": code.code,
            "premium_expires_at": user.premium_expires_at.isoformat() if user.premium_expires_at else None,
        },
    }
