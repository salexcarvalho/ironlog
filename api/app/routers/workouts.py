"""IronLog API — Workouts Cloud Mirror (`API_PLAN.md` §5.4).

O app é offline-first e escreve treino por `POST /sync/push`; `GET /sync/pull`
devolve tudo de uma vez, para reconciliar o banco local. Isso serve o app e não
serve mais ninguém: para ler uma ficha específica, paginar o histórico ou editar
um template a partir da web, não havia rota nenhuma.

`API_PLAN.md` §5.4 especifica sete endpoints para isso, com paginação por cursor
e filtro de período no histórico. Nenhum existia — a seção inteira estava por
fazer, e é a maior lacuna coerente que restava entre a spec e o código.

Tudo aqui é do usuário autenticado. Ficha sem dono (`user_id IS NULL`) é o
catálogo global de fichas prontas: aparece na listagem e na leitura, e não é
editável nem apagável por ninguém pela API — o mesmo desenho que
`muscle_groups` passou a ter.
"""

from __future__ import annotations

from datetime import date, datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.core.errors import not_found_error, validation_error
from app.models.user import UserModel
from app.models.workout import (
    WorkoutSessionExerciseModel,
    WorkoutSessionModel,
    WorkoutTemplateExerciseModel,
    WorkoutTemplateModel,
)

router = APIRouter()

#: `API_PLAN.md` §5.4 usa `?cursor=xxx&limit=20`. O cursor é o id do último item
#: da página anterior; a ordenação é estável por `(created_at desc, id desc)`,
#: então o id sozinho basta para retomar.
LIMITE_PADRAO = 20
LIMITE_MAXIMO = 100


# ── Contratos ──


class TemplateExerciseIn(BaseModel):
    exercise_id: str = Field(min_length=1, max_length=64)
    order_index: int = Field(ge=0)
    default_weight: float | None = Field(default=None, ge=0)
    default_reps: int | None = Field(default=None, ge=0)
    default_sets: int | None = Field(default=None, ge=0)


class TemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    category: str | None = Field(default=None, max_length=40)
    intensity: str | None = Field(default=None, max_length=20)
    exercises: list[TemplateExerciseIn] = Field(default_factory=list)


class TemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    category: str | None = Field(default=None, max_length=40)
    intensity: str | None = Field(default=None, max_length=20)
    #: `None` mantém os exercícios; lista (mesmo vazia) substitui o conjunto.
    exercises: list[TemplateExerciseIn] | None = None


# ── Serialização ──


def _serializar_exercicio_de_template(item: WorkoutTemplateExerciseModel) -> dict:
    return {
        "id": item.id,
        "exercise_id": item.exercise_id,
        "order_index": item.order_index,
        "default_weight": item.default_weight,
        "default_reps": item.default_reps,
        "default_sets": item.default_sets,
    }


def _serializar_template(template: WorkoutTemplateModel, exercicios: list[dict]) -> dict:
    return {
        "id": template.id,
        "user_id": template.user_id,
        "name": template.name,
        "description": template.description,
        "category": template.category,
        "intensity": template.intensity,
        "illustration_image": template.illustration_image,
        "is_public": template.is_public,
        "use_count": template.use_count,
        "exercises": exercicios,
        "created_at": template.created_at.isoformat(),
        "updated_at": template.updated_at.isoformat(),
    }


def _serializar_sessao(sessao: WorkoutSessionModel, exercicios: list[dict] | None = None) -> dict:
    corpo = {
        "id": sessao.id,
        "user_id": sessao.user_id,
        "template_id": sessao.template_id,
        "name": sessao.name,
        "started_at": sessao.started_at.isoformat(),
        "finished_at": sessao.finished_at.isoformat() if sessao.finished_at else None,
        "duration_minutes": sessao.duration_minutes,
        "total_volume_kg": sessao.total_volume_kg,
        "notes": sessao.notes,
        "created_at": sessao.created_at.isoformat(),
        "updated_at": sessao.updated_at.isoformat(),
    }
    if exercicios is not None:
        corpo["exercises"] = exercicios
    return corpo


# ── Paginação ──


async def _aplicar_cursor(session: AsyncSession, query, modelo, cursor: str | None):
    """Retoma a partir do item cujo id é `cursor`, na ordem `(created_at, id)`.

    Cursor que não existe é erro do cliente, não página vazia silenciosa: seguir
    do começo devolveria a primeira página de novo, e um cliente paginando em
    laço nunca terminaria.
    """
    if not cursor:
        return query
    ancora = (await session.execute(select(modelo).where(modelo.id == cursor))).scalar_one_or_none()
    if ancora is None:
        raise validation_error("Cursor inválido.")
    return query.where(
        or_(
            modelo.created_at < ancora.created_at,
            (modelo.created_at == ancora.created_at) & (modelo.id < ancora.id),
        )
    )


def _envelope_de_pagina(itens: list[dict], limite: int) -> dict:
    tem_mais = len(itens) > limite
    pagina = itens[:limite]
    return {
        "items": pagina,
        "next_cursor": pagina[-1]["id"] if tem_mais and pagina else None,
        "has_more": tem_mais,
    }


# ── Templates ──


@router.get("/workouts/templates")
async def list_templates(
    cursor: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=LIMITE_PADRAO, ge=1, le=LIMITE_MAXIMO),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List the user's templates plus the global ready-made catalog."""
    query = select(WorkoutTemplateModel).where(
        or_(
            WorkoutTemplateModel.user_id == user.id,
            WorkoutTemplateModel.user_id.is_(None),
        )
    )
    query = await _aplicar_cursor(session, query, WorkoutTemplateModel, cursor)
    query = query.order_by(
        WorkoutTemplateModel.created_at.desc(),
        WorkoutTemplateModel.id.desc(),
    ).limit(limit + 1)

    templates = (await session.execute(query)).scalars().all()
    exercicios_por_template = await _exercicios_por_template(session, [t.id for t in templates])
    itens = [_serializar_template(t, exercicios_por_template.get(t.id, [])) for t in templates]
    return {"success": True, "data": _envelope_de_pagina(itens, limit)}


async def _exercicios_por_template(session: AsyncSession, ids: list[str]) -> dict[str, list[dict]]:
    if not ids:
        return {}
    linhas = (
        (
            await session.execute(
                select(WorkoutTemplateExerciseModel)
                .where(WorkoutTemplateExerciseModel.template_id.in_(ids))
                .order_by(WorkoutTemplateExerciseModel.order_index)
            )
        )
        .scalars()
        .all()
    )
    agrupado: dict[str, list[dict]] = {}
    for linha in linhas:
        agrupado.setdefault(linha.template_id, []).append(_serializar_exercicio_de_template(linha))
    return agrupado


async def _carregar_template(
    session: AsyncSession,
    template_id: str,
    user: UserModel,
    *,
    apenas_proprio: bool = False,
) -> WorkoutTemplateModel:
    """Carrega um template visível ao usuário.

    `apenas_proprio` é o que separa ler de escrever: o catálogo global é legível
    por todos e não editável por ninguém. Template de outro usuário responde
    404 nos dois casos — a existência dele não é assunto de quem perguntou.
    """
    dono = (
        (WorkoutTemplateModel.user_id == user.id)
        if apenas_proprio
        else or_(
            WorkoutTemplateModel.user_id == user.id,
            WorkoutTemplateModel.user_id.is_(None),
        )
    )
    template = (
        await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id, dono))
    ).scalar_one_or_none()
    if template is None:
        raise not_found_error("Template")
    return template


async def _substituir_exercicios(
    session: AsyncSession,
    template_id: str,
    exercicios: list[TemplateExerciseIn],
) -> None:
    antigos = (
        (
            await session.execute(
                select(WorkoutTemplateExerciseModel).where(WorkoutTemplateExerciseModel.template_id == template_id)
            )
        )
        .scalars()
        .all()
    )
    for antigo in antigos:
        await session.delete(antigo)
    for indice, item in enumerate(exercicios):
        session.add(
            WorkoutTemplateExerciseModel(
                id=f"wte_{uuid4().hex[:12]}",
                template_id=template_id,
                exercise_id=item.exercise_id,
                order_index=item.order_index if item.order_index is not None else indice,
                default_weight=item.default_weight,
                default_reps=item.default_reps,
                default_sets=item.default_sets,
            )
        )


@router.post("/workouts/templates", status_code=status.HTTP_201_CREATED)
async def create_template(
    body: TemplateCreate,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create a template owned by the current user."""
    template = WorkoutTemplateModel(
        id=f"wt_{uuid4().hex[:12]}",
        user_id=user.id,
        name=body.name.strip(),
        description=body.description.strip() if body.description else None,
    )
    if body.category:
        template.category = body.category.strip()
    if body.intensity:
        template.intensity = body.intensity.strip()

    session.add(template)
    await session.flush()
    await _substituir_exercicios(session, template.id, body.exercises)
    await session.commit()
    await session.refresh(template)

    exercicios = await _exercicios_por_template(session, [template.id])
    return {"success": True, "data": _serializar_template(template, exercicios.get(template.id, []))}


@router.get("/workouts/templates/{template_id}")
async def get_template(
    template_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get one template with its exercises."""
    template = await _carregar_template(session, template_id, user)
    exercicios = await _exercicios_por_template(session, [template.id])
    return {"success": True, "data": _serializar_template(template, exercicios.get(template.id, []))}


@router.patch("/workouts/templates/{template_id}")
async def update_template(
    template_id: str,
    body: TemplateUpdate,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Update a template owned by the current user."""
    template = await _carregar_template(session, template_id, user, apenas_proprio=True)

    if body.name is not None:
        template.name = body.name.strip()
    if body.description is not None:
        template.description = body.description.strip() or None
    if body.category is not None:
        template.category = body.category.strip()
    if body.intensity is not None:
        template.intensity = body.intensity.strip()
    if body.exercises is not None:
        await _substituir_exercicios(session, template.id, body.exercises)

    template.updated_at = utc_now_naive()
    await session.commit()
    await session.refresh(template)

    exercicios = await _exercicios_por_template(session, [template.id])
    return {"success": True, "data": _serializar_template(template, exercicios.get(template.id, []))}


@router.delete("/workouts/templates/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Delete a template owned by the current user."""
    template = await _carregar_template(session, template_id, user, apenas_proprio=True)
    await _substituir_exercicios(session, template.id, [])
    await session.delete(template)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── Sessões ──


@router.get("/workouts/sessions")
async def list_sessions(
    cursor: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=LIMITE_PADRAO, ge=1, le=LIMITE_MAXIMO),
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List the user's workout history, filtered by period."""
    if from_date and to_date and from_date > to_date:
        raise validation_error("'from' não pode ser depois de 'to'.")

    query = select(WorkoutSessionModel).where(WorkoutSessionModel.user_id == user.id)
    if from_date:
        query = query.where(WorkoutSessionModel.started_at >= datetime.combine(from_date, datetime.min.time()))
    if to_date:
        # `to` é inclusivo: o cliente manda a data, não o instante.
        query = query.where(WorkoutSessionModel.started_at <= datetime.combine(to_date, datetime.max.time()))

    query = await _aplicar_cursor(session, query, WorkoutSessionModel, cursor)
    query = query.order_by(
        WorkoutSessionModel.created_at.desc(),
        WorkoutSessionModel.id.desc(),
    ).limit(limit + 1)

    sessoes = (await session.execute(query)).scalars().all()
    itens = [_serializar_sessao(s) for s in sessoes]
    return {"success": True, "data": _envelope_de_pagina(itens, limit)}


@router.get("/workouts/sessions/{session_id}")
async def get_session_detail(
    session_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get one workout session with its exercises."""
    sessao = (
        await session.execute(
            select(WorkoutSessionModel).where(
                WorkoutSessionModel.id == session_id,
                WorkoutSessionModel.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if sessao is None:
        raise not_found_error("Workout session")

    linhas = (
        (
            await session.execute(
                select(WorkoutSessionExerciseModel)
                .where(WorkoutSessionExerciseModel.session_id == sessao.id)
                .order_by(WorkoutSessionExerciseModel.order_index)
            )
        )
        .scalars()
        .all()
    )
    exercicios = [
        {
            "id": linha.id,
            "exercise_id": linha.exercise_id,
            "weight_kg": linha.weight_kg,
            "reps": linha.reps,
            "sets": linha.sets,
            "order_index": linha.order_index,
            "notes": linha.notes,
            "is_completed": linha.is_completed,
        }
        for linha in linhas
    ]
    return {"success": True, "data": _serializar_sessao(sessao, exercicios)}
