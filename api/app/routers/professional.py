"""IronLog API — Prescrição e alunos (`API_PLAN.md` §8.3 e §8.4).

Cinco endpoints da spec não existiam:

    POST  /professionals/{id}/workouts              §8.3
    GET   /users/me/assigned-workouts               §8.3
    PATCH /users/me/assigned-workouts/{id}/progress §8.3
    GET   /professional/students                    §8.4
    GET   /professional/students/{id}/progress      §8.4

`GET /professional/dashboard`, o sexto da §8.4, já existia em
`routers/consultations.py` — fica lá, mover seria mudança sem relação.

**Quem é aluno.** Não inventei definição: `get_professional_dashboard` já conta
`active_clients` como os `client_user_id` distintos de consultas com aquele
profissional cujo status normaliza para `confirmed`. É essa a definição usada
aqui, pela mesma função (`raw_consultation_statuses`), para que a listagem de
alunos e o número no painel não possam discordar — que é exatamente o defeito
que esta auditoria encontrou entre `exercise_count` e a listagem de exercícios.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.consultation_status import raw_consultation_statuses
from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.core.errors import not_found_error, validation_error
from app.models.assigned_workout import (
    STATUS_DE_PRESCRICAO,
    AssignedWorkoutExerciseModel,
    AssignedWorkoutModel,
)
from app.models.consultation import ConsultationModel
from app.models.marketplace import ProfessionalProfileModel
from app.models.user import UserModel
from app.models.workout import WorkoutSessionModel

router = APIRouter()


# ── Contratos ──


class PrescricaoExercicioIn(BaseModel):
    exercise_id: str = Field(min_length=1, max_length=64)
    order_index: int = Field(default=0, ge=0)
    target_sets: int | None = Field(default=None, ge=0)
    target_reps: int | None = Field(default=None, ge=0)
    target_weight_kg: float | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=500)


class PrescricaoIn(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    exercises: list[PrescricaoExercicioIn] = Field(default_factory=list)


class ProgressoIn(BaseModel):
    status: str | None = Field(default=None, max_length=20)
    progress_percent: int | None = Field(default=None, ge=0, le=100)
    notes: str | None = Field(default=None, max_length=2000)


# ── Vínculo profissional ↔ aluno ──


async def _perfil_do_profissional(session: AsyncSession, user_id: str) -> ProfessionalProfileModel:
    perfil = (
        await session.execute(select(ProfessionalProfileModel).where(ProfessionalProfileModel.user_id == user_id))
    ).scalar_one_or_none()
    if perfil is None:
        raise not_found_error("Professional profile")
    return perfil


async def _ids_dos_alunos(session: AsyncSession, professional_user_id: str) -> list[str]:
    """Mesma definição que o painel do profissional já usa."""
    linhas = await session.execute(
        select(func.distinct(ConsultationModel.client_user_id)).where(
            ConsultationModel.professional_user_id == professional_user_id,
            ConsultationModel.status.in_(raw_consultation_statuses("confirmed")),
        )
    )
    return [linha for (linha,) in linhas.all() if linha]


async def _exigir_aluno(session: AsyncSession, professional_user_id: str, student_id: str) -> None:
    """Aluno de outro profissional responde 404, não 403."""
    if student_id not in await _ids_dos_alunos(session, professional_user_id):
        raise not_found_error("Student")


# ── Serialização ──


def _serializar_prescricao(
    prescricao: AssignedWorkoutModel,
    exercicios: list[AssignedWorkoutExerciseModel],
) -> dict:
    return {
        "id": prescricao.id,
        "professional_user_id": prescricao.professional_user_id,
        "student_user_id": prescricao.student_user_id,
        "name": prescricao.name,
        "notes": prescricao.notes,
        "status": prescricao.status,
        "progress_percent": prescricao.progress_percent,
        "student_notes": prescricao.student_notes,
        "created_at": prescricao.created_at.isoformat(),
        "updated_at": prescricao.updated_at.isoformat(),
        "completed_at": prescricao.completed_at.isoformat() if prescricao.completed_at else None,
        "exercises": [
            {
                "id": item.id,
                "exercise_id": item.exercise_id,
                "order_index": item.order_index,
                "target_sets": item.target_sets,
                "target_reps": item.target_reps,
                "target_weight_kg": item.target_weight_kg,
                "notes": item.notes,
            }
            for item in exercicios
        ],
    }


async def _exercicios_da_prescricao(session: AsyncSession, prescricao_id: str) -> list[AssignedWorkoutExerciseModel]:
    return list(
        (
            await session.execute(
                select(AssignedWorkoutExerciseModel)
                .where(AssignedWorkoutExerciseModel.assigned_workout_id == prescricao_id)
                .order_by(AssignedWorkoutExerciseModel.order_index)
            )
        )
        .scalars()
        .all()
    )


# ── §8.3 — Prescrição ──


@router.post("/professionals/{professional_id}/workouts", status_code=201)
async def create_assigned_workout(
    professional_id: str,
    body: PrescricaoIn,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Professional prescribes a workout for one of their students."""
    perfil = await _perfil_do_profissional(session, user.id)
    if perfil.id != professional_id:
        # O id no caminho é o do perfil profissional. Prescrever em nome de
        # outro é o mesmo que prescrever para o aluno de outro.
        raise not_found_error("Professional profile")

    if body.student_id == user.id:
        raise validation_error("Não é possível prescrever treino para si mesmo.")
    await _exigir_aluno(session, user.id, body.student_id)

    prescricao = AssignedWorkoutModel(
        id=f"aw_{uuid4().hex[:12]}",
        professional_user_id=user.id,
        student_user_id=body.student_id,
        name=body.name.strip(),
        notes=body.notes.strip() if body.notes else None,
    )
    session.add(prescricao)
    await session.flush()

    for indice, item in enumerate(body.exercises):
        session.add(
            AssignedWorkoutExerciseModel(
                id=f"awe_{uuid4().hex[:12]}",
                assigned_workout_id=prescricao.id,
                exercise_id=item.exercise_id,
                order_index=item.order_index if item.order_index is not None else indice,
                target_sets=item.target_sets,
                target_reps=item.target_reps,
                target_weight_kg=item.target_weight_kg,
                notes=item.notes,
            )
        )

    await session.commit()
    await session.refresh(prescricao)
    exercicios = await _exercicios_da_prescricao(session, prescricao.id)
    return {"success": True, "data": _serializar_prescricao(prescricao, exercicios)}


@router.get("/users/me/assigned-workouts")
async def list_my_assigned_workouts(
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get workouts assigned to the current user by a professional."""
    query = select(AssignedWorkoutModel).where(AssignedWorkoutModel.student_user_id == user.id)
    if status_filter:
        normalizado = status_filter.strip().lower()
        if normalizado not in STATUS_DE_PRESCRICAO:
            raise validation_error(f"Status inválido: {status_filter}. Use um de: {', '.join(STATUS_DE_PRESCRICAO)}.")
        query = query.where(AssignedWorkoutModel.status == normalizado)

    prescricoes = (await session.execute(query.order_by(AssignedWorkoutModel.created_at.desc()))).scalars().all()
    itens = [_serializar_prescricao(p, await _exercicios_da_prescricao(session, p.id)) for p in prescricoes]
    return {"success": True, "data": itens}


@router.patch("/users/me/assigned-workouts/{assigned_workout_id}/progress")
async def update_assigned_workout_progress(
    assigned_workout_id: str,
    body: ProgressoIn,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Student reports progress on an assigned workout."""
    prescricao = (
        await session.execute(
            select(AssignedWorkoutModel).where(
                AssignedWorkoutModel.id == assigned_workout_id,
                # Só o aluno mexe no próprio progresso. Prescrição de outra
                # pessoa responde 404.
                AssignedWorkoutModel.student_user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if prescricao is None:
        raise not_found_error("Assigned workout")

    if body.status is not None:
        normalizado = body.status.strip().lower()
        if normalizado not in STATUS_DE_PRESCRICAO:
            raise validation_error(f"Status inválido: {body.status}. Use um de: {', '.join(STATUS_DE_PRESCRICAO)}.")
        prescricao.status = normalizado

    if body.progress_percent is not None:
        prescricao.progress_percent = body.progress_percent
        # Chegar a 100% sem dizer o status é o caso comum do app; concluir sem
        # marcar concluído deixaria a listagem do profissional mentindo.
        if body.progress_percent == 100 and body.status is None:
            prescricao.status = "completed"

    if body.notes is not None:
        prescricao.student_notes = body.notes.strip() or None

    if prescricao.status == "completed":
        prescricao.progress_percent = 100
        prescricao.completed_at = prescricao.completed_at or utc_now_naive()
    else:
        prescricao.completed_at = None

    prescricao.updated_at = utc_now_naive()
    await session.commit()
    await session.refresh(prescricao)

    exercicios = await _exercicios_da_prescricao(session, prescricao.id)
    return {"success": True, "data": _serializar_prescricao(prescricao, exercicios)}


# ── §8.4 — Alunos ──


@router.get("/professional/students")
async def list_students(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List the professional's students."""
    await _perfil_do_profissional(session, user.id)
    ids = await _ids_dos_alunos(session, user.id)
    if not ids:
        return {"success": True, "data": []}

    alunos = (await session.execute(select(UserModel).where(UserModel.id.in_(ids)))).scalars().all()
    prescricoes = (
        (
            await session.execute(
                select(AssignedWorkoutModel).where(
                    AssignedWorkoutModel.professional_user_id == user.id,
                    AssignedWorkoutModel.student_user_id.in_(ids),
                )
            )
        )
        .scalars()
        .all()
    )
    por_aluno: dict[str, list[AssignedWorkoutModel]] = {}
    for prescricao in prescricoes:
        por_aluno.setdefault(prescricao.student_user_id, []).append(prescricao)

    return {
        "success": True,
        "data": [
            {
                "user_id": aluno.id,
                "name": aluno.name,
                # E-mail fica de fora: o profissional não precisa dele para
                # acompanhar treino, e a listagem seria uma via de coleta.
                "avatar_url": aluno.avatar_url,
                "assigned_workouts": len(por_aluno.get(aluno.id, [])),
                "completed_workouts": sum(1 for p in por_aluno.get(aluno.id, []) if p.status == "completed"),
            }
            for aluno in sorted(alunos, key=lambda a: a.name.lower())
        ],
    }


@router.get("/professional/students/{student_id}/progress")
async def get_student_progress(
    student_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get a student's progress report, for their professional."""
    await _perfil_do_profissional(session, user.id)
    await _exigir_aluno(session, user.id, student_id)

    totais = (
        await session.execute(
            select(
                func.count(WorkoutSessionModel.id),
                func.coalesce(func.sum(WorkoutSessionModel.total_volume_kg), 0),
                func.coalesce(func.avg(WorkoutSessionModel.duration_minutes), 0),
                func.max(WorkoutSessionModel.started_at),
            ).where(WorkoutSessionModel.user_id == student_id)
        )
    ).one()
    total_sessoes, volume_total, duracao_media, ultimo_treino = totais

    prescricoes = (
        (
            await session.execute(
                select(AssignedWorkoutModel)
                .where(
                    AssignedWorkoutModel.professional_user_id == user.id,
                    AssignedWorkoutModel.student_user_id == student_id,
                )
                .order_by(AssignedWorkoutModel.created_at.desc())
            )
        )
        .scalars()
        .all()
    )

    return {
        "success": True,
        "data": {
            "student_user_id": student_id,
            "total_sessions": int(total_sessoes or 0),
            "total_volume_kg": float(volume_total or 0),
            "avg_duration_minutes": round(float(duracao_media or 0), 1),
            "last_workout_at": ultimo_treino.isoformat() if ultimo_treino else None,
            "assigned_workouts": [
                {
                    "id": p.id,
                    "name": p.name,
                    "status": p.status,
                    "progress_percent": p.progress_percent,
                    "student_notes": p.student_notes,
                    "created_at": p.created_at.isoformat(),
                    "completed_at": p.completed_at.isoformat() if p.completed_at else None,
                }
                for p in prescricoes
            ],
        },
    }
