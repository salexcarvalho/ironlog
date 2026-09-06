"""IronLog API — Análise de treino (`API_PLAN.md` §9.1, §9.2, §9.3).

Três das sete rotas de §9. As outras quatro continuam no inventário.

**Não há modelo de aprendizado aqui, e o código não finge que há.** A spec pede
XGBoost em §9.1, Isolation Forest em §9.2 e um LLM em §9.3. Nada disso existe no
projeto: não há modelo treinado, não há dado rotulado e não há pipeline de
treino. O que existe é o histórico de treino do próprio usuário, e as três
respostas saem dele por regra explícita.

A consequência prática dessa escolha é que o campo `method` de §9.1 diz
`"Epley"`, e não `"Epley + ML adjustment"` como no exemplo da spec. Escrever a
segunda coisa seria descrever no contrato da API um componente que não roda.

O que a regra ganha em troca: custo zero por chamada, resposta igual para a
mesma entrada, e um `reasoning` que cita os números que o usuário pode conferir
no próprio histórico. Trocar por modelo depois não muda o contrato — muda o que
preenche `confidence`, `reasoning` e `method`.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.core.errors import permission_denied_error, validation_error
from app.models.exercise import ExerciseModel, MuscleGroupModel
from app.models.user import UserModel
from app.models.user_streak import UserStreakModel
from app.models.workout import WorkoutSessionExerciseModel, WorkoutSessionModel

router = APIRouter()

#: Barra e anilhas menores que isto não existem na maioria das academias.
INCREMENTO_MINIMO_KG = 2.5

#: Abaixo disso, "usuários parecidos" seria um punhado de pessoas
#: identificáveis por quem conhece a academia. O agregado só sai com massa.
MINIMO_PARA_AGREGADO = 5

#: Sem aumento de carga por este tempo, com treino acontecendo, é platô.
DIAS_PARA_PLATO = 14


# ── Schemas ──


class ProgressionRequest(BaseModel):
    exercise_id: str
    current_weight: float = Field(ge=0)
    current_reps: int = Field(ge=1, le=100)
    current_sets: int = Field(default=3, ge=1, le=20)


class Suggestion(BaseModel):
    recommended_weight: float
    recommended_reps: int
    recommended_sets: int
    confidence: float
    reasoning: str
    risk_level: str
    estimated_success_probability: float


class Estimated1RM(BaseModel):
    current: float
    projected_next_month: float
    method: str


class SimilarUsers(BaseModel):
    count: int
    avg_weekly_progress: float | None = None
    avg_time_to_next_milestone: int | None = None


class ProgressionResponse(BaseModel):
    suggestion: Suggestion
    estimated_1rm: Estimated1RM
    similar_users_progression: SimilarUsers


class PlateauRequest(BaseModel):
    exercise_id: str
    period_days: int = Field(default=30, ge=7, le=365)
    #: A spec põe `user_id` no corpo. Aceito para não quebrar o contrato, mas
    #: só vale se for o próprio: aceitar o de outra pessoa transformaria a rota
    #: em leitura do histórico alheio por qualquer usuário autenticado.
    user_id: str | None = None


class PlateauSuggestion(BaseModel):
    type: str
    action: str
    reasoning: str
    expected_outcome: str


class PlateauResponse(BaseModel):
    is_plateau: bool
    exercise_id: str
    plateau_duration_days: int
    severity: str
    analysis: str
    contributing_factors: list[str]
    suggestions: list[PlateauSuggestion]


class Insight(BaseModel):
    type: str
    category: str
    title: str
    description: str
    data_points: dict[str, Any]


class WeeklySummary(BaseModel):
    total_workouts: int
    total_volume_kg: float
    avg_duration_minutes: int
    muscle_groups_hit: list[str]
    muscle_groups_missed: list[str]
    balance_score: float


class WeeklyInsightsResponse(BaseModel):
    week: str
    generated_at: str
    insights: list[Insight]
    weekly_summary: WeeklySummary


# ── Cálculo ──


def _epley(peso: float, reps: int) -> float:
    """1RM estimado. Fórmula de Epley, publicada e conferível.

    Perde precisão acima de ~12 repetições, o que é a limitação conhecida dela —
    e é por isso que `confidence` cai quando o histórico é curto.
    """
    return round(peso * (1 + reps / 30), 1)


def _arredondar_para_anilha(peso: float) -> float:
    return round(peso / INCREMENTO_MINIMO_KG) * INCREMENTO_MINIMO_KG


async def _historico_do_exercicio(
    session: AsyncSession, user_id: str, exercise_id: str, desde: datetime | None = None
) -> list[tuple[datetime, float, int]]:
    """(quando, maior peso, repetições daquele peso) por sessão, mais recente primeiro.

    Só sessões encerradas: sessão aberta e nunca finalizada não é treino feito,
    e entraria como se fosse.
    """
    condicoes = [
        WorkoutSessionModel.user_id == user_id,
        WorkoutSessionModel.finished_at.is_not(None),
        WorkoutSessionExerciseModel.exercise_id == exercise_id,
        WorkoutSessionExerciseModel.weight_kg.is_not(None),
    ]
    if desde is not None:
        condicoes.append(WorkoutSessionModel.started_at >= desde)

    resultado = await session.execute(
        select(
            WorkoutSessionModel.started_at,
            WorkoutSessionExerciseModel.weight_kg,
            WorkoutSessionExerciseModel.reps,
        )
        .join(WorkoutSessionModel, WorkoutSessionModel.id == WorkoutSessionExerciseModel.session_id)
        .where(and_(*condicoes))
        .order_by(WorkoutSessionModel.started_at.desc())
    )

    melhor_por_sessao: dict[datetime, tuple[float, int]] = {}
    for quando, peso, reps in resultado.all():
        atual = melhor_por_sessao.get(quando)
        if atual is None or peso > atual[0]:
            melhor_por_sessao[quando] = (float(peso), int(reps or 1))
    return [(q, p, r) for q, (p, r) in sorted(melhor_por_sessao.items(), reverse=True)]


async def _agregado_de_pares(session: AsyncSession, user_id: str, exercise_id: str) -> SimilarUsers:
    """Progresso médio de quem mais treina o mesmo exercício.

    Só sai com pelo menos `MINIMO_PARA_AGREGADO` pessoas além de quem perguntou.
    Abaixo disso, a "média" descreveria um punhado de gente identificável por
    quem conhece a academia — e o número não teria valor estatístico de todo
    jeito. Nesse caso volta `count: 0` e as médias nulas, que é o honesto.
    """
    resultado = await session.execute(
        select(
            WorkoutSessionModel.user_id,
            func.min(WorkoutSessionExerciseModel.weight_kg),
            func.max(WorkoutSessionExerciseModel.weight_kg),
            func.min(WorkoutSessionModel.started_at),
            func.max(WorkoutSessionModel.started_at),
        )
        .join(WorkoutSessionModel, WorkoutSessionModel.id == WorkoutSessionExerciseModel.session_id)
        .where(
            and_(
                WorkoutSessionExerciseModel.exercise_id == exercise_id,
                WorkoutSessionExerciseModel.weight_kg.is_not(None),
                WorkoutSessionModel.user_id != user_id,
                WorkoutSessionModel.finished_at.is_not(None),
            )
        )
        .group_by(WorkoutSessionModel.user_id)
    )
    linhas = resultado.all()
    if len(linhas) < MINIMO_PARA_AGREGADO:
        return SimilarUsers(count=0)

    progressos: list[float] = []
    for _, menor, maior, primeiro, ultimo in linhas:
        semanas = max((ultimo - primeiro).days / 7, 1)
        progressos.append((float(maior) - float(menor)) / semanas)

    media = sum(progressos) / len(progressos)
    # Semanas até o próximo incremento de anilha, no ritmo médio observado.
    semanas_ate_marco = math.ceil(INCREMENTO_MINIMO_KG / media) if media > 0 else None
    return SimilarUsers(
        count=len(linhas),
        avg_weekly_progress=round(media, 2),
        avg_time_to_next_milestone=semanas_ate_marco * 7 if semanas_ate_marco else None,
    )


# ── §9.1 ──


@router.post("/ai/suggest-progression", response_model=ProgressionResponse)
async def suggest_progression(
    body: ProgressionRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ProgressionResponse:
    """Sugere a carga do próximo treino a partir do histórico do exercício.

    A regra tem três saídas, e o `reasoning` diz qual delas foi usada e por quê:

    1. **Sem histórico** — mantém a carga. Sugerir aumento para quem o servidor
       nunca viu treinar é chute com aparência de recomendação.
    2. **Repetições baixas** — mantém a carga e sobe a meta de repetições. Subir
       peso de quem ainda não fecha a série é como se lesiona.
    3. **Três sessões firmes na mesma carga** — sobe uma anilha.
    """
    exercicio = (
        await session.execute(select(ExerciseModel).where(ExerciseModel.id == body.exercise_id))
    ).scalar_one_or_none()
    if exercicio is None:
        raise validation_error(f"Exercício não encontrado: {body.exercise_id}")

    historico = await _historico_do_exercicio(session, user.id, body.exercise_id)
    sessoes = len(historico)
    dias_desde_o_ultimo = (utc_now_naive() - historico[0][0]).days if historico else None

    # Confiança cresce com histórico e para de crescer: nenhuma quantidade de
    # sessões passadas torna a previsão certa.
    confianca = round(min(0.95, 0.30 + 0.10 * sessoes), 2)

    if dias_desde_o_ultimo is None or dias_desde_o_ultimo > 21:
        risco = "high"
    elif dias_desde_o_ultimo > 10:
        risco = "moderate"
    else:
        risco = "low"

    peso = body.current_weight
    reps = body.current_reps
    ultimas = [p for _, p, _ in historico[:3]]
    firme_na_carga = len(ultimas) == 3 and all(abs(p - body.current_weight) < 0.01 for p in ultimas)

    if sessoes == 0:
        peso_sugerido, reps_sugeridas = peso, reps
        motivo = (
            f"Sem sessões registradas de {exercicio.name}. Mantenha "
            f"{peso:g}kg × {reps} e registre os treinos: a sugestão precisa de histórico."
        )
    elif reps < 8:
        peso_sugerido, reps_sugeridas = peso, reps + 1
        motivo = (
            f"Você está fechando {reps} repetições com {peso:g}kg. Antes de subir carga, "
            f"chegue a 8: tente {reps + 1} na próxima."
        )
    elif firme_na_carga:
        peso_sugerido = _arredondar_para_anilha(peso + INCREMENTO_MINIMO_KG)
        reps_sugeridas = max(8, reps - 2)
        motivo = (
            f"Três sessões seguidas com {peso:g}kg × {reps} repetições em {exercicio.name}. "
            f"Suba para {peso_sugerido:g}kg e mire {reps_sugeridas} repetições."
        )
    else:
        peso_sugerido, reps_sugeridas = peso, reps
        motivo = (
            f"Registrei {sessoes} sessão(ões) de {exercicio.name}, mas a carga ainda varia. "
            f"Repita {peso:g}kg × {reps} até fechar três sessões iguais."
        )

    if risco == "high" and peso_sugerido > peso:
        peso_sugerido = peso
        motivo += f" Ajuste segurado: {dias_desde_o_ultimo} dias sem treinar este exercício."

    rm_atual = _epley(peso, reps)
    # Projeção pelo ritmo do próprio usuário, não por média de ninguém.
    if sessoes >= 2:
        mais_antigo = historico[-1]
        semanas = max((historico[0][0] - mais_antigo[0]).days / 7, 1)
        por_semana = (_epley(historico[0][1], historico[0][2]) - _epley(*mais_antigo[1:])) / semanas
    else:
        por_semana = 0.0
    projetado = round(max(rm_atual, rm_atual + por_semana * 4), 1)

    return ProgressionResponse(
        suggestion=Suggestion(
            recommended_weight=peso_sugerido,
            recommended_reps=reps_sugeridas,
            recommended_sets=body.current_sets,
            confidence=confianca,
            reasoning=motivo,
            risk_level=risco,
            # Deriva da confiança e do risco, e nada mais. Um número com três
            # casas aqui sugeriria uma precisão que a regra não tem.
            estimated_success_probability=round(confianca * {"low": 1.0, "moderate": 0.85, "high": 0.6}[risco], 2),
        ),
        estimated_1rm=Estimated1RM(
            current=rm_atual,
            projected_next_month=projetado,
            # A spec escreve "Epley + ML adjustment". Não há ML: dizer que há
            # descreveria no contrato um componente que não roda.
            method="Epley",
        ),
        similar_users_progression=await _agregado_de_pares(session, user.id, body.exercise_id),
    )


# ── §9.2 ──


@router.post("/ai/detect-plateau", response_model=PlateauResponse)
async def detect_plateau(
    body: PlateauRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> PlateauResponse:
    """Diz se a carga estagnou e o que costuma destravar.

    Platô é carga que não sobe **com treino acontecendo**. Quem parou de treinar
    não está em platô, está parado, e a resposta para os dois casos é diferente.
    """
    if body.user_id and body.user_id != user.id:
        raise permission_denied_error("plateau", "read")

    exercicio = (
        await session.execute(select(ExerciseModel).where(ExerciseModel.id == body.exercise_id))
    ).scalar_one_or_none()
    if exercicio is None:
        raise validation_error(f"Exercício não encontrado: {body.exercise_id}")

    agora = utc_now_naive()
    inicio = agora - timedelta(days=body.period_days)
    historico = await _historico_do_exercicio(session, user.id, body.exercise_id, desde=inicio)

    if len(historico) < 3:
        return PlateauResponse(
            is_plateau=False,
            exercise_id=body.exercise_id,
            plateau_duration_days=0,
            severity="none",
            analysis=(
                f"{len(historico)} sessão(ões) de {exercicio.name} em {body.period_days} dias. "
                "Poucas para dizer se a carga estagnou."
            ),
            contributing_factors=[],
            suggestions=[],
        )

    maior = max(p for _, p, _ in historico)
    # Quando o recorde apareceu pela primeira vez — não a última.
    primeira_vez = min(q for q, p, _ in historico if abs(p - maior) < 0.01)
    dias_no_topo = (agora - primeira_vez).days
    em_plato = dias_no_topo >= DIAS_PARA_PLATO

    metade = inicio + timedelta(days=body.period_days / 2)
    antes = [(q, p, r) for q, p, r in historico if q < metade]
    depois = [(q, p, r) for q, p, r in historico if q >= metade]

    fatores: list[str] = []
    if antes and len(depois) < len(antes):
        fatores.append(f"Frequência caiu de {len(antes)} para {len(depois)} sessões na segunda metade do período")
    volume_antes = sum(p * r for _, p, r in antes)
    volume_depois = sum(p * r for _, p, r in depois)
    if volume_antes > 0 and volume_depois < volume_antes:
        queda = round((1 - volume_depois / volume_antes) * 100)
        if queda >= 10:
            fatores.append(f"Volume no exercício caiu {queda}% na segunda metade do período")
    if exercicio.muscle_group_id:
        variacao = await session.execute(
            select(func.count(func.distinct(WorkoutSessionExerciseModel.exercise_id)))
            .join(
                WorkoutSessionModel,
                WorkoutSessionModel.id == WorkoutSessionExerciseModel.session_id,
            )
            .join(ExerciseModel, ExerciseModel.id == WorkoutSessionExerciseModel.exercise_id)
            .where(
                and_(
                    WorkoutSessionModel.user_id == user.id,
                    WorkoutSessionModel.started_at >= inicio,
                    ExerciseModel.muscle_group_id == exercicio.muscle_group_id,
                )
            )
        )
        if (variacao.scalar() or 0) <= 1:
            fatores.append("Sem variação de exercício para este grupo muscular no período")

    if not em_plato:
        return PlateauResponse(
            is_plateau=False,
            exercise_id=body.exercise_id,
            plateau_duration_days=dias_no_topo,
            severity="none",
            analysis=(
                f"Sua melhor carga em {exercicio.name} é {maior:g}kg, atingida há "
                f"{dias_no_topo} dias. Abaixo de {DIAS_PARA_PLATO} dias ainda é progressão normal."
            ),
            contributing_factors=fatores,
            suggestions=[],
        )

    if dias_no_topo < 21:
        gravidade = "mild"
    elif dias_no_topo <= 42:
        gravidade = "moderate"
    else:
        gravidade = "severe"

    sugestoes = [
        PlateauSuggestion(
            type="deload",
            action="Reduza a carga em 10% por uma semana",
            reasoning="Deload permite recuperação do sistema nervoso central",
            expected_outcome="Retomar progressão na semana seguinte",
        ),
        PlateauSuggestion(
            type="variation",
            action=f"Troque {exercicio.name} por uma variação durante duas semanas",
            reasoning="Variação de estímulo quebra a adaptação",
            expected_outcome="Novo estímulo neuromuscular",
        ),
    ]
    if any("Volume" in f or "Frequência" in f for f in fatores):
        sugestoes.append(
            PlateauSuggestion(
                type="volume",
                action="Adicione uma série por exercício",
                reasoning="O volume caiu no período — o estímulo diminuiu junto",
                expected_outcome="Aumento do volume semanal total",
            )
        )

    return PlateauResponse(
        is_plateau=True,
        exercise_id=body.exercise_id,
        plateau_duration_days=dias_no_topo,
        severity=gravidade,
        analysis=f"Sua carga em {exercicio.name} está em {maior:g}kg há {dias_no_topo} dias.",
        contributing_factors=fatores,
        suggestions=sugestoes,
    )


# ── §9.3 ──


@router.get("/ai/weekly-insights", response_model=WeeklyInsightsResponse)
async def weekly_insights(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> WeeklyInsightsResponse:
    """Comparativo da semana com a anterior, por grupo muscular.

    A semana é a ISO — segunda a domingo — e não "os últimos sete dias": é a
    unidade em que as pessoas pensam o treino, e a que o rótulo `2026-W15` da
    spec nomeia.
    """
    agora = utc_now_naive()
    inicio_da_semana = (agora - timedelta(days=agora.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    inicio_da_anterior = inicio_da_semana - timedelta(days=7)

    async def _volume_por_grupo(desde: datetime, ate: datetime) -> dict[str, float]:
        resultado = await session.execute(
            select(
                MuscleGroupModel.name,
                func.sum(
                    WorkoutSessionExerciseModel.weight_kg
                    * WorkoutSessionExerciseModel.reps
                    * func.coalesce(WorkoutSessionExerciseModel.sets, 1)
                ),
            )
            .join(
                WorkoutSessionModel,
                WorkoutSessionModel.id == WorkoutSessionExerciseModel.session_id,
            )
            .join(ExerciseModel, ExerciseModel.id == WorkoutSessionExerciseModel.exercise_id)
            .join(MuscleGroupModel, MuscleGroupModel.id == ExerciseModel.muscle_group_id)
            .where(
                and_(
                    WorkoutSessionModel.user_id == user.id,
                    WorkoutSessionModel.finished_at.is_not(None),
                    WorkoutSessionModel.started_at >= desde,
                    WorkoutSessionModel.started_at < ate,
                    WorkoutSessionExerciseModel.weight_kg.is_not(None),
                )
            )
            .group_by(MuscleGroupModel.name)
        )
        return {nome: float(volume or 0) for nome, volume in resultado.all()}

    desta = await _volume_por_grupo(inicio_da_semana, agora + timedelta(seconds=1))
    da_anterior = await _volume_por_grupo(inicio_da_anterior, inicio_da_semana)

    sessoes = (
        (
            await session.execute(
                select(WorkoutSessionModel).where(
                    and_(
                        WorkoutSessionModel.user_id == user.id,
                        WorkoutSessionModel.finished_at.is_not(None),
                        WorkoutSessionModel.started_at >= inicio_da_semana,
                    )
                )
            )
        )
        .scalars()
        .all()
    )

    grupos = (await session.execute(select(MuscleGroupModel.name).order_by(MuscleGroupModel.name))).scalars().all()
    treinados = sorted(desta)
    faltando = [g for g in grupos if g not in desta]

    insights: list[Insight] = []
    for grupo, volume in sorted(desta.items(), key=lambda kv: -kv[1]):
        anterior = da_anterior.get(grupo, 0.0)
        if anterior > 0 and volume > anterior:
            variacao = round((volume / anterior - 1) * 100)
            if variacao >= 10:
                insights.append(
                    Insight(
                        type="positive",
                        category="volume",
                        title=f"Volume de {grupo} subiu {variacao}%",
                        description=(
                            f"Seu volume de {grupo} foi de {anterior:.0f}kg para {volume:.0f}kg "
                            "em relação à semana passada."
                        ),
                        data_points={
                            "previous_volume_kg": round(anterior),
                            "current_volume_kg": round(volume),
                            "change_percent": variacao,
                        },
                    )
                )
                break

    # Só grupo que já foi treinado alguma vez vira alerta: cobrar de alguém um
    # grupo que essa pessoa nunca treinou é ruído, não aviso.
    for grupo in faltando:
        if grupo in da_anterior:
            insights.append(
                Insight(
                    type="warning",
                    category="balance",
                    title=f"{grupo} ficou de fora esta semana",
                    description=(
                        f"Você treinou {grupo} na semana passada e ainda não nesta. "
                        "Desequilíbrio entre grupos aumenta risco de lesão."
                    ),
                    data_points={"muscle_group": grupo, "previous_volume_kg": round(da_anterior[grupo])},
                )
            )
            break

    sequencia = (
        await session.execute(select(UserStreakModel).where(UserStreakModel.user_id == user.id))
    ).scalar_one_or_none()
    if sequencia and sequencia.current_streak > 0 and sequencia.last_workout_date:
        # `last_workout_date` já é `date`, não `datetime`: chamar `.date()` nele
        # estourava com AttributeError na primeira sequência ativa.
        dias_parado = (agora.date() - sequencia.last_workout_date).days
        if dias_parado >= 1:
            insights.append(
                Insight(
                    type="tip",
                    category="consistency",
                    title="Sequência em risco",
                    description=(
                        f"Sua sequência de {sequencia.current_streak} dia(s) termina se você não treinar hoje."
                    ),
                    data_points={
                        "current_streak": sequencia.current_streak,
                        "days_since_last_workout": dias_parado,
                    },
                )
            )

    duracoes = [s.duration_minutes for s in sessoes if s.duration_minutes]
    return WeeklyInsightsResponse(
        week=f"{agora.isocalendar().year}-W{agora.isocalendar().week:02d}",
        generated_at=agora.isoformat(),
        insights=insights,
        weekly_summary=WeeklySummary(
            total_workouts=len(sessoes),
            total_volume_kg=round(sum(desta.values()), 1),
            avg_duration_minutes=round(sum(duracoes) / len(duracoes)) if duracoes else 0,
            muscle_groups_hit=treinados,
            muscle_groups_missed=faltando,
            # Fração dos grupos disponíveis que foram treinados. Sem catálogo de
            # grupos não há denominador, e o score seria uma divisão por zero
            # disfarçada de nota.
            balance_score=round(len(treinados) / len(grupos), 2) if grupos else 0.0,
        ),
    )
