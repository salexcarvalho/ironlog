"""IronLog API — Online consultations router."""

import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.models.consultation import ConsultationMessageModel, ConsultationModel
from app.models.marketplace import ProfessionalProfileModel
from app.models.user import UserModel

router = APIRouter()


class CreateConsultationRequest(BaseModel):
    professional_id: str = Field(min_length=6, max_length=64)
    plan: str = Field(default="single_session", max_length=40)
    topic: str | None = Field(default=None, max_length=200)
    initial_message: str | None = Field(default=None, max_length=1200)
    scheduled_at: datetime | None = None


class SendConsultationMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    kind: str = Field(default="text", max_length=24)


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
    if status in {"pending", "confirmed", "completed", "cancelled"}:
        return status
    return "pending"


async def _load_consultation_for_user(
    consultation_id: str,
    user_id: str,
    session: AsyncSession,
) -> ConsultationModel:
    consultation = (
        await session.execute(
            select(ConsultationModel).where(ConsultationModel.id == consultation_id)
        )
    ).scalar_one_or_none()

    if consultation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consultation not found",
        )

    if user_id not in {consultation.client_user_id, consultation.professional_user_id}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this consultation",
        )
    return consultation


def _serialize_consultation(
    consultation: ConsultationModel,
    professional_profile: ProfessionalProfileModel | None = None,
    client_user: UserModel | None = None,
    professional_user: UserModel | None = None,
) -> dict:
    return {
        "id": consultation.id,
        "client_user_id": consultation.client_user_id,
        "professional_user_id": consultation.professional_user_id,
        "professional_profile_id": consultation.professional_profile_id,
        "status": _normalize_consultation_status(consultation.status),
        "plan": consultation.plan,
        "topic": consultation.topic,
        "scheduled_at": consultation.scheduled_at.isoformat()
        if consultation.scheduled_at
        else None,
        "ended_at": consultation.ended_at.isoformat() if consultation.ended_at else None,
        "last_message_at": consultation.last_message_at.isoformat()
        if consultation.last_message_at
        else None,
        "created_at": consultation.created_at.isoformat(),
        "updated_at": consultation.updated_at.isoformat(),
        "professional_profile": {
            "id": professional_profile.id,
            "display_name": professional_profile.display_name,
            "headline": professional_profile.headline,
            "city": professional_profile.city,
            "state": professional_profile.state,
            "session_price_brl": professional_profile.session_price_brl,
        }
        if professional_profile
        else None,
        "client_user": {
            "id": client_user.id,
            "name": client_user.name,
            "avatar_url": client_user.avatar_url,
        }
        if client_user
        else None,
        "professional_user": {
            "id": professional_user.id,
            "name": professional_user.name,
            "avatar_url": professional_user.avatar_url,
        }
        if professional_user
        else None,
    }


@router.get("/consultations")
async def list_consultations(
    status_filter: str | None = Query(default=None, alias="status", max_length=30),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    query = select(ConsultationModel).where(
        (ConsultationModel.client_user_id == user.id)
        | (ConsultationModel.professional_user_id == user.id)
    )
    if status_filter:
        normalized_filter = _normalize_consultation_status(status_filter)
        if normalized_filter == "confirmed":
            query = query.where(ConsultationModel.status.in_(["confirmed", "active"]))
        else:
            query = query.where(ConsultationModel.status == normalized_filter)

    query = query.order_by(
        ConsultationModel.last_message_at.desc().nullslast(),
        ConsultationModel.created_at.desc(),
    )
    consultations = (await session.execute(query)).scalars().all()
    if not consultations:
        return {"success": True, "data": []}

    profile_ids = {c.professional_profile_id for c in consultations}
    user_ids = {
        uid
        for c in consultations
        for uid in (c.client_user_id, c.professional_user_id)
    }

    profiles = (
        await session.execute(
            select(ProfessionalProfileModel).where(
                ProfessionalProfileModel.id.in_(profile_ids)
            )
        )
    ).scalars().all()
    profiles_by_id = {p.id: p for p in profiles}

    users = (
        await session.execute(select(UserModel).where(UserModel.id.in_(user_ids)))
    ).scalars().all()
    users_by_id = {u.id: u for u in users}

    data = [
        _serialize_consultation(
            consultation=c,
            professional_profile=profiles_by_id.get(c.professional_profile_id),
            client_user=users_by_id.get(c.client_user_id),
            professional_user=users_by_id.get(c.professional_user_id),
        )
        for c in consultations
    ]
    return {"success": True, "data": data}


@router.post("/consultations")
async def create_consultation(
    payload: CreateConsultationRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    professional_profile = (
        await session.execute(
            select(ProfessionalProfileModel).where(
                ProfessionalProfileModel.id == payload.professional_id,
                ProfessionalProfileModel.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()

    if professional_profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Professional not found",
        )

    if professional_profile.user_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot open a consultation with your own profile",
        )

    consultation = ConsultationModel(
        id=f"con_{uuid.uuid4().hex[:12]}",
        client_user_id=user.id,
        professional_user_id=professional_profile.user_id,
        professional_profile_id=professional_profile.id,
        status="confirmed",
        plan=payload.plan.strip() or "single_session",
        topic=payload.topic.strip() if payload.topic else None,
        scheduled_at=payload.scheduled_at,
    )
    session.add(consultation)
    await session.flush()

    if payload.initial_message and payload.initial_message.strip():
        message = ConsultationMessageModel(
            id=f"cmg_{uuid.uuid4().hex[:12]}",
            consultation_id=consultation.id,
            sender_user_id=user.id,
            content=payload.initial_message.strip(),
        )
        consultation.last_message_at = message.created_at
        session.add(message)

    await session.commit()
    await session.refresh(consultation)

    return {
        "success": True,
        "data": _serialize_consultation(
            consultation=consultation,
            professional_profile=professional_profile,
        ),
    }


@router.get("/consultations/{consultation_id}")
async def get_consultation_detail(
    consultation_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    consultation = await _load_consultation_for_user(consultation_id, user.id, session)

    profile = (
        await session.execute(
            select(ProfessionalProfileModel).where(
                ProfessionalProfileModel.id == consultation.professional_profile_id
            )
        )
    ).scalar_one_or_none()
    client_user = (
        await session.execute(
            select(UserModel).where(UserModel.id == consultation.client_user_id)
        )
    ).scalar_one_or_none()
    professional_user = (
        await session.execute(
            select(UserModel).where(UserModel.id == consultation.professional_user_id)
        )
    ).scalar_one_or_none()

    return {
        "success": True,
        "data": _serialize_consultation(
            consultation=consultation,
            professional_profile=profile,
            client_user=client_user,
            professional_user=professional_user,
        ),
    }


@router.get("/consultations/{consultation_id}/messages")
async def get_consultation_messages(
    consultation_id: str,
    limit: int = Query(default=100, ge=1, le=500),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await _load_consultation_for_user(consultation_id, user.id, session)
    messages = (
        await session.execute(
            select(ConsultationMessageModel)
            .where(ConsultationMessageModel.consultation_id == consultation_id)
            .order_by(ConsultationMessageModel.created_at.asc())
            .limit(limit)
        )
    ).scalars().all()

    sender_ids = {m.sender_user_id for m in messages}
    users = (
        await session.execute(select(UserModel).where(UserModel.id.in_(sender_ids)))
    ).scalars().all()
    users_by_id = {u.id: u for u in users}

    return {
        "success": True,
        "data": [
            {
                "id": m.id,
                "consultation_id": m.consultation_id,
                "sender_user_id": m.sender_user_id,
                "content": m.content,
                "kind": m.kind,
                "created_at": m.created_at.isoformat(),
                "sender": {
                    "id": users_by_id[m.sender_user_id].id,
                    "name": users_by_id[m.sender_user_id].name,
                    "avatar_url": users_by_id[m.sender_user_id].avatar_url,
                }
                if m.sender_user_id in users_by_id
                else None,
            }
            for m in messages
        ],
    }


@router.post("/consultations/{consultation_id}/messages")
async def send_consultation_message(
    consultation_id: str,
    payload: SendConsultationMessageRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    consultation = await _load_consultation_for_user(consultation_id, user.id, session)
    normalized_status = _normalize_consultation_status(consultation.status)
    if normalized_status in {"completed", "cancelled"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Consultation is not active",
        )

    message = ConsultationMessageModel(
        id=f"cmg_{uuid.uuid4().hex[:12]}",
        consultation_id=consultation.id,
        sender_user_id=user.id,
        content=payload.content.strip(),
        kind=payload.kind.strip() or "text",
    )
    consultation.last_message_at = message.created_at
    consultation.updated_at = utc_now_naive()
    session.add(message)
    await session.commit()

    return {
        "success": True,
        "data": {
            "id": message.id,
            "consultation_id": message.consultation_id,
            "sender_user_id": message.sender_user_id,
            "content": message.content,
            "kind": message.kind,
            "created_at": message.created_at.isoformat(),
        },
    }


@router.post("/consultations/{consultation_id}/video-call")
async def create_consultation_video_call(
    consultation_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    consultation = await _load_consultation_for_user(consultation_id, user.id, session)
    normalized_status = _normalize_consultation_status(consultation.status)
    if normalized_status in {"completed", "cancelled"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Consultation is not active",
        )

    room_token = uuid.uuid4().hex
    return {
        "success": True,
        "data": {
            "provider": "mock",
            "room_id": f"room_{consultation.id}",
            "join_url": f"https://meet.ironlog.app/{consultation.id}?token={room_token}",
            "expires_in_seconds": 3600,
        },
    }


@router.get("/professional/dashboard")
async def get_professional_dashboard(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    profile = (
        await session.execute(
            select(ProfessionalProfileModel).where(
                ProfessionalProfileModel.user_id == user.id
            )
        )
    ).scalar_one_or_none()

    if profile is None:
        return {
            "success": True,
            "data": {
                "has_profile": False,
                "profile_id": None,
                "active_consultations": 0,
                "total_consultations": 0,
                "active_clients": 0,
                "messages_last_7_days": 0,
            },
        }

    total_consultations = int(
        (
            await session.execute(
                select(func.count(ConsultationModel.id)).where(
                    ConsultationModel.professional_user_id == user.id
                )
            )
        ).scalar()
        or 0
    )
    active_consultations = int(
        (
            await session.execute(
                select(func.count(ConsultationModel.id)).where(
                    ConsultationModel.professional_user_id == user.id,
                    ConsultationModel.status.in_(["confirmed", "active"]),
                )
            )
        ).scalar()
        or 0
    )
    active_clients = int(
        (
            await session.execute(
                select(func.count(func.distinct(ConsultationModel.client_user_id))).where(
                    ConsultationModel.professional_user_id == user.id,
                    ConsultationModel.status.in_(["confirmed", "active"]),
                )
            )
        ).scalar()
        or 0
    )

    since = utc_now_naive() - timedelta(days=7)
    messages_last_7_days = int(
        (
            await session.execute(
                select(func.count(ConsultationMessageModel.id))
                .join(
                    ConsultationModel,
                    ConsultationModel.id == ConsultationMessageModel.consultation_id,
                )
                .where(
                    ConsultationModel.professional_user_id == user.id,
                    ConsultationMessageModel.created_at >= since,
                )
            )
        ).scalar()
        or 0
    )

    return {
        "success": True,
        "data": {
            "has_profile": True,
            "profile_id": profile.id,
            "active_consultations": active_consultations,
            "total_consultations": total_consultations,
            "active_clients": active_clients,
            "messages_last_7_days": messages_last_7_days,
        },
    }
