"""IronLog API — AI router (OpenRouter/OpenAI gateway)."""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user, require_premium
from app.core.logger import logger
from app.models.exercise import ExerciseModel
from app.models.privacy import AuditLogModel
from app.models.user import UserModel
from app.models.workout import WorkoutTemplateExerciseModel, WorkoutTemplateModel

router = APIRouter()


class AIProviderConfigResponse(BaseModel):
    provider: str
    model: str
    fallback_provider: str | None = None
    fallback_model: str | None = None


class WorkoutPlanGenerateRequest(BaseModel):
    objective: str = Field(..., min_length=3, max_length=120)
    level: str = Field(default="intermediate", max_length=32)
    days_per_week: int = Field(default=4, ge=1, le=7)
    duration_minutes: int = Field(default=60, ge=15, le=180)
    equipment: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=600)
    category: str = Field(default="Hipertrofia", max_length=40)
    intensity: str = Field(default="Intermediário", max_length=20)
    template_name: str | None = Field(default=None, max_length=120)
    save_as_template: bool = True


class ExerciseItem(BaseModel):
    name: str
    sets: int | None = None
    reps: str | None = None
    rest_seconds: int | None = None
    intensity: str | None = None


class SessionItem(BaseModel):
    day: str
    focus: str
    exercises: list[ExerciseItem]


class WorkoutPlanGenerateResponse(BaseModel):
    title: str
    rationale: str
    sessions: list[SessionItem]
    provider: str
    model: str
    latency_ms: int
    fallback_used: bool = False
    saved_template_id: str | None = None
    saved_template_name: str | None = None
    saved_exercise_count: int = 0


ALLOWED_TEMPLATE_CATEGORIES = {"Hipertrofia", "Emagrecimento", "Força", "Funcional", "Cardio"}
ALLOWED_TEMPLATE_INTENSITIES = {"Iniciante", "Intermediário", "Avançado"}


def _normalize_template_category(value: str) -> str:
    normalized = (value or "").strip().title()
    if normalized not in ALLOWED_TEMPLATE_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid category. Allowed: {', '.join(sorted(ALLOWED_TEMPLATE_CATEGORIES))}",
        )
    return normalized


def _normalize_template_intensity(value: str) -> str:
    normalized = (value or "").strip().title()
    if normalized not in ALLOWED_TEMPLATE_INTENSITIES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid intensity. Allowed: {', '.join(sorted(ALLOWED_TEMPLATE_INTENSITIES))}",
        )
    return normalized


def _infer_modality_from_category(category: str) -> tuple[str, str]:
    if category == "Cardio":
        return "cardio", "time"
    if category == "Funcional":
        return "functional", "interval"
    if category == "Emagrecimento":
        return "conditioning", "interval"
    return "strength", "strength"


def _extract_default_reps(raw_reps: str | None) -> int | None:
    if not raw_reps:
        return None
    digits = "".join(ch if ch.isdigit() else " " for ch in raw_reps).split()
    if not digits:
        return None
    try:
        return int(digits[0])
    except ValueError:
        return None


async def _get_or_create_exercise_id(
    *,
    session: AsyncSession,
    user_id: str,
    exercise_name: str,
    category: str,
) -> str:
    normalized_name = exercise_name.strip()
    existing = await session.execute(
        select(ExerciseModel).where(func.lower(ExerciseModel.name) == normalized_name.lower()).limit(1)
    )
    exercise = existing.scalar_one_or_none()
    if exercise:
        return exercise.id

    modality, tracking_type = _infer_modality_from_category(category)
    exercise = ExerciseModel(
        id=f"ex_ai_{uuid.uuid4().hex[:10]}",
        name=normalized_name[:120],
        muscle_group_id=None,
        modality=modality,
        tracking_type=tracking_type,
        is_default=False,
        user_id=user_id,
    )
    session.add(exercise)
    await session.flush()
    return exercise.id


async def _save_plan_as_template(
    *,
    session: AsyncSession,
    user: UserModel,
    body: WorkoutPlanGenerateRequest,
    plan: dict[str, Any],
) -> tuple[str | None, str | None, int]:
    if not body.save_as_template:
        return None, None, 0

    category = _normalize_template_category(body.category)
    intensity = _normalize_template_intensity(body.intensity)
    template_name = (body.template_name or str(plan.get("title") or "").strip() or f"Plano IA — {body.objective}")[:120]
    template_description = str(plan.get("rationale") or "").strip() or f"Plano gerado por IA para {body.objective}."

    template = WorkoutTemplateModel(
        id=f"tpl_ai_{uuid.uuid4().hex[:10]}",
        user_id=user.id,
        name=template_name,
        description=template_description,
        category=category,
        intensity=intensity,
        is_public=False,
        created_at=utc_now_naive(),
        updated_at=utc_now_naive(),
    )
    session.add(template)
    await session.flush()

    order_index = 0
    for session_item in plan.get("sessions", []):
        exercises = session_item.get("exercises", []) if isinstance(session_item, dict) else []
        for ex in exercises:
            if not isinstance(ex, dict):
                continue
            exercise_name = str(ex.get("name") or "").strip()
            if not exercise_name:
                continue
            exercise_id = await _get_or_create_exercise_id(
                session=session,
                user_id=user.id,
                exercise_name=exercise_name,
                category=category,
            )
            session.add(
                WorkoutTemplateExerciseModel(
                    id=f"tplex_ai_{uuid.uuid4().hex[:10]}",
                    template_id=template.id,
                    exercise_id=exercise_id,
                    order_index=order_index,
                    default_sets=ex.get("sets") if isinstance(ex.get("sets"), int) else None,
                    default_reps=_extract_default_reps(ex.get("reps")),
                    default_weight=None,
                )
            )
            order_index += 1

    return template.id, template.name, order_index


def _provider_config() -> tuple[str, str, str | None, str | None]:
    provider = settings.ai_provider
    if provider == "openai":
        model = settings.openai_model
        fallback_provider = "openrouter" if (settings.openrouter_api_key or "").strip() else None
        fallback_model = settings.openrouter_model if fallback_provider else None
    else:
        provider = "openrouter"
        model = settings.openrouter_model
        fallback_provider = "openai" if (settings.openai_api_key or "").strip() else None
        fallback_model = settings.openai_model if fallback_provider else None
    return provider, model, fallback_provider, fallback_model


def _default_workout_plan(data: WorkoutPlanGenerateRequest) -> dict[str, Any]:
    days = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    sessions: list[dict[str, Any]] = []
    for i in range(data.days_per_week):
        focus = (
            ("Força - Superior" if i % 2 == 0 else "Força - Inferior")
            if "cardio" not in data.objective.lower()
            else "Cardio / Condicionamento"
        )
        sessions.append(
            {
                "day": days[i],
                "focus": focus,
                "exercises": [
                    {"name": "Agachamento Livre", "sets": 4, "reps": "6-8", "rest_seconds": 120, "intensity": "RPE 8"},
                    {"name": "Supino Reto", "sets": 4, "reps": "6-8", "rest_seconds": 120, "intensity": "RPE 8"},
                    {"name": "Remada Curvada", "sets": 3, "reps": "8-10", "rest_seconds": 90, "intensity": "RPE 7"},
                ],
            }
        )
    return {
        "title": f"Plano IA — {data.objective}",
        "rationale": (
            f"Plano fallback com foco em {data.objective}, nível {data.level}, "
            f"{data.days_per_week}x por semana e duração média de {data.duration_minutes} minutos."
        ),
        "sessions": sessions,
    }


def _build_prompt(data: WorkoutPlanGenerateRequest) -> str:
    return (
        "Você é um treinador experiente. Gere um plano de treino em JSON válido. "
        "Responda APENAS JSON com shape: "
        "{title:string,rationale:string,sessions:[{day:string,focus:string,"
        "exercises:[{name:string,sets:number|null,reps:string|null,"
        "rest_seconds:number|null,intensity:string|null}]}]}. "
        "Sem markdown, sem texto fora do JSON.\n\n"
        f"Objetivo: {data.objective}\n"
        f"Nível: {data.level}\n"
        f"Dias por semana: {data.days_per_week}\n"
        f"Duração por sessão (min): {data.duration_minutes}\n"
        f"Equipamentos: {', '.join(data.equipment) if data.equipment else 'não informado'}\n"
        f"Limitações: {', '.join(data.limitations) if data.limitations else 'nenhuma'}\n"
        f"Notas adicionais: {data.notes or 'nenhuma'}\n"
    )


async def _call_openrouter(prompt: str, model: str) -> str:
    api_key = (settings.openrouter_api_key or "").strip()
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not configured")

    payload = {
        "model": model,
        "temperature": 0.4,
        "messages": [
            {"role": "system", "content": "Você responde somente JSON válido."},
            {"role": "user", "content": prompt},
        ],
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://ironlog.app",
        "X-Title": "IronLog",
    }
    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(settings.openrouter_base_url, json=payload, headers=headers)
    response.raise_for_status()
    body = response.json()
    return body.get("choices", [{}])[0].get("message", {}).get("content", "")


async def _call_openai(prompt: str, model: str) -> str:
    api_key = (settings.openai_api_key or "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    payload = {
        "model": model,
        "temperature": 0.4,
        "messages": [
            {"role": "system", "content": "You must respond with valid JSON only."},
            {"role": "user", "content": prompt},
        ],
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            json=payload,
            headers=headers,
        )
    response.raise_for_status()
    body = response.json()
    return body.get("choices", [{}])[0].get("message", {}).get("content", "")


def _parse_plan(raw_content: str, fallback: WorkoutPlanGenerateRequest) -> dict[str, Any]:
    text = raw_content.strip()
    if text.startswith("```"):
        text = text.replace("```json", "").replace("```", "").strip()
    try:
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("Invalid AI response payload")
        if "sessions" not in parsed or not isinstance(parsed["sessions"], list):
            raise ValueError("Missing sessions in AI response")
        return parsed
    except Exception:
        return _default_workout_plan(fallback)


@router.get("/ai/providers/config", response_model=AIProviderConfigResponse)
async def get_ai_provider_config(_: UserModel = Depends(get_current_user)):
    provider, model, fallback_provider, fallback_model = _provider_config()
    return AIProviderConfigResponse(
        provider=provider,
        model=model,
        fallback_provider=fallback_provider,
        fallback_model=fallback_model,
    )


@router.post("/ai/workout-plan/generate", response_model=WorkoutPlanGenerateResponse)
async def generate_workout_plan(
    body: WorkoutPlanGenerateRequest,
    request: Request,
    # Geração de plano é recurso pago: o app já a trata assim
    # (`PremiumFeatureCodes.aiWorkoutPlan`) e o endpoint irmão de IA,
    # `/analytics/plateau-detection`, também exige premium. Sem o guard aqui,
    # quem chamasse a API direto gerava plano de graça — e cada chamada consome
    # tokens de LLM pagos, então a exposição era de custo, não só de receita.
    user: UserModel = Depends(require_premium),
    session: AsyncSession = Depends(get_session),
):
    provider, model, fallback_provider, fallback_model = _provider_config()
    _normalize_template_category(body.category)
    _normalize_template_intensity(body.intensity)
    started = time.perf_counter()
    prompt = _build_prompt(body)

    raw_content = ""
    used_provider = provider
    used_model = model
    fallback_used = False

    try:
        if provider == "openai":
            raw_content = await _call_openai(prompt, model)
        else:
            raw_content = await _call_openrouter(prompt, model)
    except Exception as primary_error:
        if fallback_provider and fallback_model:
            fallback_used = True
            used_provider = fallback_provider
            used_model = fallback_model
            try:
                if fallback_provider == "openai":
                    raw_content = await _call_openai(prompt, fallback_model)
                else:
                    raw_content = await _call_openrouter(prompt, fallback_model)
            except Exception as fallback_error:
                logger.warning(
                    "ai.generate.failed user=%s provider=%s model=%s fallback=%s err=%s",
                    user.id,
                    provider,
                    model,
                    fallback_provider,
                    fallback_error,
                )
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"AI provider unavailable: {fallback_error}",
                ) from fallback_error
        else:
            logger.warning(
                "ai.generate.failed user=%s provider=%s model=%s err=%s",
                user.id,
                provider,
                model,
                primary_error,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"AI provider unavailable: {primary_error}",
            ) from primary_error

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    plan = _parse_plan(raw_content, body)
    saved_template_id: str | None = None
    saved_template_name: str | None = None
    saved_exercise_count = 0

    try:
        saved_template_id, saved_template_name, saved_exercise_count = await _save_plan_as_template(
            session=session,
            user=user,
            body=body,
            plan=plan,
        )
    except Exception as save_error:
        logger.warning("ai.generate.template_save_failed user=%s err=%s", user.id, save_error)
        await session.rollback()

    logger.info(
        "ai.generate.ok user=%s provider=%s model=%s latency_ms=%s fallback=%s",
        user.id,
        used_provider,
        used_model,
        elapsed_ms,
        fallback_used,
    )

    gym_id = request.headers.get("X-Gym-Id")
    safe_payload = {
        "provider": used_provider,
        "model": used_model,
        "fallback_used": fallback_used,
        "latency_ms": elapsed_ms,
        "days_per_week": body.days_per_week,
        "duration_minutes": body.duration_minutes,
        "equipment_count": len(body.equipment),
        "limitations_count": len(body.limitations),
        "sessions_count": len(plan.get("sessions", [])),
        "saved_template_id": saved_template_id,
        "saved_exercise_count": saved_exercise_count,
    }
    session.add(
        AuditLogModel(
            id=f"audit_{uuid.uuid4().hex[:12]}",
            actor_user_id=user.id,
            gym_id=gym_id,
            resource_type="ai_workout_plan",
            action="generate",
            payload=json.dumps(safe_payload, ensure_ascii=False),
            ip_address=(request.client.host if request.client else None),
            user_agent=request.headers.get("user-agent"),
        )
    )
    await session.commit()

    return WorkoutPlanGenerateResponse(
        title=str(plan.get("title", "Plano IA")),
        rationale=str(plan.get("rationale", "Plano gerado automaticamente.")),
        sessions=plan.get("sessions", []),
        provider=used_provider,
        model=used_model,
        latency_ms=elapsed_ms,
        fallback_used=fallback_used,
        saved_template_id=saved_template_id,
        saved_template_name=saved_template_name,
        saved_exercise_count=saved_exercise_count,
    )
