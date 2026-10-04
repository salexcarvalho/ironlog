"""IronLog API — Desafios (`API_PLAN.md` §7.4).

A spec descreve as três rotas em três linhas: "List active challenges", "Join a
challenge", "Get challenge leaderboard". Sem schema, sem regra de pontuação,
sem definição de "active". O que preenche essas lacunas aqui:

- **Ativo** é `is_active` ligado e a data de hoje dentro de `[start_date,
  end_date]`. Desafio marcado ativo mas com prazo vencido não aparece: quem
  entrasse não teria como progredir.
- **Progresso** é a contagem de treinos concluídos do usuário dentro do
  período. É o único número que os dados sustentam, e é o que `target` conta no
  dashboard, onde o campo é descrito como quantidade de treinos.
- **Leaderboard** ordena por progresso e desempata pela ordem de inscrição —
  quem entrou antes fica na frente, que é a única outra informação disponível e
  não depende de quem consultou primeiro.

O progresso não é gravado. Um contador teria que ser mantido em sincronia a
cada treino, sincronização, correção e exclusão; a contagem sai do histórico,
que já é a fonte de verdade.

`gym_id` é obrigatório em toda consulta, como em qualquer dado de usuário neste
projeto: desafio é da academia, e o ranking de uma não pode vazar para outra.
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.core.errors import not_found_error, validation_error
from app.core.tenant import TenantContext, get_tenant_context
from app.models.management import ChallengeParticipantModel, GymChallengeModel
from app.models.user import UserModel
from app.models.workout import WorkoutSessionModel

router = APIRouter()


class ChallengeItem(BaseModel):
    id: str
    title: str
    description: str
    type: str
    target: int
    xp_bonus: int
    start_date: str
    end_date: str
    participant_count: int
    joined: bool
    progress: int
    completed: bool


class LeaderboardEntry(BaseModel):
    position: int
    user_id: str
    user_name: str
    progress: int
    completed: bool


class JoinResponse(BaseModel):
    challenge_id: str
    joined: bool
    participant_count: int


async def _treinos_no_periodo(
    session: AsyncSession,
    user_ids: list[str],
    inicio: datetime,
    fim: datetime,
) -> dict[str, int]:
    """Treinos concluídos por usuário dentro do período, numa consulta só.

    `finished_at` não nulo: sessão aberta e nunca encerrada não é treino feito.
    """
    if not user_ids:
        return {}
    resultado = await session.execute(
        select(WorkoutSessionModel.user_id, func.count())
        .where(
            and_(
                WorkoutSessionModel.user_id.in_(user_ids),
                WorkoutSessionModel.finished_at.is_not(None),
                WorkoutSessionModel.started_at >= inicio,
                WorkoutSessionModel.started_at <= fim,
            )
        )
        .group_by(WorkoutSessionModel.user_id)
    )
    return {user_id: total for user_id, total in resultado.all()}


async def _contagem_de_participantes(session: AsyncSession, ids: list[str]) -> dict[str, int]:
    if not ids:
        return {}
    resultado = await session.execute(
        select(ChallengeParticipantModel.challenge_id, func.count())
        .where(ChallengeParticipantModel.challenge_id.in_(ids))
        .group_by(ChallengeParticipantModel.challenge_id)
    )
    return {challenge_id: total for challenge_id, total in resultado.all()}


async def _desafio_da_academia(session: AsyncSession, challenge_id: str, gym_id: str) -> GymChallengeModel:
    resultado = await session.execute(
        select(GymChallengeModel).where(and_(GymChallengeModel.id == challenge_id, GymChallengeModel.gym_id == gym_id))
    )
    linha = resultado.scalar_one_or_none()
    if linha is None:
        raise not_found_error("Challenge")
    return linha


@router.get("/challenges", response_model=list[ChallengeItem])
async def list_challenges(
    user: UserModel = Depends(get_current_user),
    tenant_ctx: TenantContext = Depends(get_tenant_context),
    session: AsyncSession = Depends(get_session),
) -> list[ChallengeItem]:
    """Desafios ativos da academia, com o progresso de quem pediu."""
    agora = utc_now_naive()
    resultado = await session.execute(
        select(GymChallengeModel)
        .where(
            and_(
                GymChallengeModel.gym_id == tenant_ctx.gym_id,
                GymChallengeModel.is_active.is_(True),
                GymChallengeModel.start_date <= agora,
                GymChallengeModel.end_date >= agora,
            )
        )
        .order_by(GymChallengeModel.end_date.asc())
    )
    desafios = list(resultado.scalars().all())
    if not desafios:
        return []

    ids = [d.id for d in desafios]
    contagem = await _contagem_de_participantes(session, ids)

    inscritos = await session.execute(
        select(ChallengeParticipantModel.challenge_id).where(
            and_(
                ChallengeParticipantModel.challenge_id.in_(ids),
                ChallengeParticipantModel.user_id == user.id,
            )
        )
    )
    meus = set(inscritos.scalars().all())

    itens = []
    for desafio in desafios:
        # O período é por desafio, então a contagem é por desafio. São poucos
        # ativos ao mesmo tempo; agrupar por período economizaria pouco e
        # esconderia a regra.
        progresso = (await _treinos_no_periodo(session, [user.id], desafio.start_date, desafio.end_date)).get(
            user.id, 0
        )
        itens.append(
            ChallengeItem(
                id=desafio.id,
                title=desafio.title,
                description=desafio.description,
                type=desafio.type,
                target=desafio.target,
                xp_bonus=desafio.xp_bonus,
                start_date=desafio.start_date.isoformat(),
                end_date=desafio.end_date.isoformat(),
                participant_count=contagem.get(desafio.id, 0),
                joined=desafio.id in meus,
                progress=progresso,
                completed=progresso >= desafio.target,
            )
        )
    return itens


@router.post("/challenges/{challenge_id}/join", response_model=JoinResponse)
async def join_challenge(
    challenge_id: str,
    user: UserModel = Depends(get_current_user),
    tenant_ctx: TenantContext = Depends(get_tenant_context),
    session: AsyncSession = Depends(get_session),
) -> JoinResponse:
    """Inscreve quem pediu no desafio. Entrar de novo não duplica."""
    desafio = await _desafio_da_academia(session, challenge_id, tenant_ctx.gym_id)

    agora = utc_now_naive()
    if not desafio.is_active or desafio.end_date < agora:
        raise validation_error("Desafio encerrado.")

    ja_inscrito = await session.execute(
        select(ChallengeParticipantModel).where(
            and_(
                ChallengeParticipantModel.challenge_id == challenge_id,
                ChallengeParticipantModel.user_id == user.id,
            )
        )
    )
    if ja_inscrito.scalar_one_or_none() is None:
        session.add(
            ChallengeParticipantModel(
                id=f"chp_{uuid.uuid4().hex[:10]}",
                challenge_id=challenge_id,
                user_id=user.id,
            )
        )
        await session.commit()

    contagem = await _contagem_de_participantes(session, [challenge_id])
    return JoinResponse(
        challenge_id=challenge_id,
        joined=True,
        participant_count=contagem.get(challenge_id, 0),
    )


@router.get("/challenges/{challenge_id}/leaderboard", response_model=list[LeaderboardEntry])
async def challenge_leaderboard(
    challenge_id: str,
    tenant_ctx: TenantContext = Depends(get_tenant_context),
    session: AsyncSession = Depends(get_session),
) -> list[LeaderboardEntry]:
    """Participantes ordenados por progresso; empate resolve por inscrição."""
    desafio = await _desafio_da_academia(session, challenge_id, tenant_ctx.gym_id)

    resultado = await session.execute(
        select(ChallengeParticipantModel, UserModel.name)
        .join(UserModel, UserModel.id == ChallengeParticipantModel.user_id)
        .where(ChallengeParticipantModel.challenge_id == challenge_id)
        .order_by(ChallengeParticipantModel.joined_at.asc())
    )
    participantes = list(resultado.all())
    if not participantes:
        return []

    progresso = await _treinos_no_periodo(
        session,
        [p.user_id for p, _ in participantes],
        desafio.start_date,
        desafio.end_date,
    )

    ordenados = sorted(
        participantes,
        key=lambda item: (-progresso.get(item[0].user_id, 0), item[0].joined_at),
    )
    return [
        LeaderboardEntry(
            position=posicao,
            user_id=participante.user_id,
            user_name=nome,
            progress=progresso.get(participante.user_id, 0),
            completed=progresso.get(participante.user_id, 0) >= desafio.target,
        )
        for posicao, (participante, nome) in enumerate(ordenados, start=1)
    ]
