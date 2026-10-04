"""IronLog API — Sync router with real DB persistence.

Handles offline→cloud data synchronization.
Strategy: last-write-wins with conflict detection.
"""

import base64
import binascii
import contextlib
import uuid
from datetime import date, datetime

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import and_, delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import parse_iso_to_naive_utc, utc_now_iso, utc_now_naive
from app.core.dependencies import get_current_user
from app.core.rate_limiter import sync_rate_limit
from app.models.management import GymAchievementModel, UserAchievementModel
from app.models.sync import (
    AchievementSync,
    SyncConflict,
    SyncedItem,
    SyncPullResponse,
    SyncPushRequest,
    SyncPushResponse,
    SyncResolveRequest,
    SyncResolveResponse,
)
from app.models.user import UserModel
from app.models.user_level import UserLevelModel
from app.models.user_streak import UserStreakModel
from app.models.workout import (
    SyncLogModel,
    WorkoutSessionExerciseModel,
    WorkoutSessionModel,
    WorkoutTemplateExerciseModel,
    WorkoutTemplateModel,
)

router = APIRouter()


def _now_iso() -> str:
    return utc_now_iso()


async def _replace_session_exercises(
    session_id: str,
    exercises: list[dict],
    db: AsyncSession,
) -> None:
    """Replace session exercises atomically for sync upsert."""
    await db.execute(
        delete(WorkoutSessionExerciseModel).where(
            WorkoutSessionExerciseModel.session_id == session_id,
        )
    )

    for idx, exercise in enumerate(exercises):
        db.add(
            WorkoutSessionExerciseModel(
                id=exercise.get("id") or f"wse_{uuid.uuid4().hex[:12]}",
                session_id=session_id,
                exercise_id=exercise.get("exercise_id", ""),
                weight_kg=exercise.get("weight_kg"),
                reps=exercise.get("reps"),
                sets=exercise.get("sets"),
                order_index=exercise.get("order_index", idx),
                notes=exercise.get("notes"),
                is_completed=exercise.get("is_completed", True),
            )
        )


# ── Gamificação: nível e sequência ──
#
# As duas viviam só no app. O `/sync/push` já recebia operações de `streak`
# (API_PLAN.md §5.3 as traz na request de exemplo) e devolvia
# `status: "error"`, e `user_level` nem era enviado pelo cliente. Resultado:
# quem reinstalava o app ou trocava de aparelho perdia XP e sequência.
#
# São upsert por usuário, não create/update: cada conta tem um nível e uma
# sequência, então `type` não muda o comportamento — o que importa é o dado
# mais recente ganhar.


async def _upsert_user_level(data: dict, user_id: str, session: AsyncSession) -> None:
    result = await session.execute(select(UserLevelModel).where(UserLevelModel.user_id == user_id))
    atual = result.scalar_one_or_none()

    level = int(data.get("level") or 1)
    xp = int(data.get("xp") or 0)
    title = data.get("title")

    if atual is None:
        session.add(
            UserLevelModel(
                id=data.get("id") or f"lv_{uuid.uuid4().hex[:12]}",
                user_id=user_id,
                level=level,
                xp=xp,
                title=title,
                updated_at=utc_now_naive(),
            )
        )
        return

    # XP só sobe. Um aparelho com dado velho não pode rebaixar o usuário —
    # é o cenário normal de quem usa dois aparelhos e sincroniza o atrasado
    # por último.
    if xp >= atual.xp:
        atual.level = level
        atual.xp = xp
        atual.title = title or atual.title
        atual.updated_at = utc_now_naive()
        session.add(atual)


def _parse_optional_date(value) -> date | None:
    if not value:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return parse_iso_to_naive_utc(str(value)).date()
    except Exception:
        return None


async def _upsert_user_streak(data: dict, user_id: str, session: AsyncSession) -> None:
    result = await session.execute(select(UserStreakModel).where(UserStreakModel.user_id == user_id))
    atual = result.scalar_one_or_none()

    current = int(data.get("current_streak") or 0)
    longest = int(data.get("longest_streak") or 0)
    last = _parse_optional_date(data.get("last_workout_date"))

    if atual is None:
        session.add(
            UserStreakModel(
                id=data.get("id") or f"st_{uuid.uuid4().hex[:12]}",
                user_id=user_id,
                current_streak=current,
                longest_streak=max(current, longest),
                last_workout_date=last,
                updated_at=utc_now_naive(),
            )
        )
        return

    atual.current_streak = current
    # O recorde é histórico: nunca diminui, nem quando um aparelho manda um
    # valor menor por estar desatualizado.
    atual.longest_streak = max(longest, current, atual.longest_streak)
    if last and (atual.last_workout_date is None or last > atual.last_workout_date):
        atual.last_workout_date = last
    atual.updated_at = utc_now_naive()
    session.add(atual)


async def _upsert_workout_template(data: dict, op_id: str, user_id: str, session: AsyncSession) -> str:
    """Grava um modelo de treino e substitui seus exercícios.

    O app já enviava operações de `workout_template` e a API as descartava com
    `status: "error"` por só tratar `workout_session`. Como o cliente olhava
    apenas o HTTP 200, ele reportava "N modelos sincronizados" para modelos que
    nunca saíram do aparelho.
    """
    template_id = data.get("id") or op_id
    result = await session.execute(
        select(WorkoutTemplateModel).where(
            WorkoutTemplateModel.id == template_id,
            WorkoutTemplateModel.user_id == user_id,
        )
    )
    template = result.scalar_one_or_none()

    if template is None:
        template = WorkoutTemplateModel(
            id=template_id,
            user_id=user_id,
            name=data.get("name") or "Treino",
            description=data.get("description"),
        )
    else:
        template.name = data.get("name") or template.name
        template.description = data.get("description")
        template.updated_at = utc_now_naive()
    session.add(template)
    await session.flush()

    await session.execute(
        delete(WorkoutTemplateExerciseModel).where(WorkoutTemplateExerciseModel.template_id == template.id)
    )
    for idx, exercicio in enumerate(data.get("exercises") or []):
        session.add(
            WorkoutTemplateExerciseModel(
                id=exercicio.get("id") or f"tplex_{uuid.uuid4().hex[:12]}",
                template_id=template.id,
                exercise_id=exercicio["exercise_id"],
                order_index=exercicio.get("order_index", idx),
                default_weight=exercicio.get("default_weight_kg") or exercicio.get("default_weight"),
                default_reps=exercicio.get("default_reps"),
                default_sets=exercicio.get("default_sets"),
            )
        )
    return template.id


async def _registrar_conquista(data: dict, user_id: str, session: AsyncSession) -> bool:
    """Grava o desbloqueio. Devolve False se a conquista não existe.

    `entity: "achievement"` já era aceita pelo `Literal`, mas caía no `else` e
    voltava como `status: "error"`: conquista desbloqueada no aparelho nunca
    chegava ao servidor. Faltava a tabela, criada na migration 021.

    O `gym_id` vem da própria conquista, não do cliente — quem desbloqueou não
    escolhe em qual academia isso conta.
    """
    achievement_id = (data.get("achievement_id") or "").strip()
    if not achievement_id:
        return False

    resultado = await session.execute(select(GymAchievementModel).where(GymAchievementModel.id == achievement_id))
    conquista = resultado.scalar_one_or_none()
    if conquista is None:
        return False

    ja_tem = await session.execute(
        select(UserAchievementModel).where(
            UserAchievementModel.user_id == user_id,
            UserAchievementModel.achievement_id == achievement_id,
        )
    )
    if ja_tem.scalar_one_or_none() is not None:
        # Desbloquear de novo não é erro: o app reenvia o lote quando a rede cai.
        return True

    quando = data.get("unlocked_at")
    session.add(
        UserAchievementModel(
            id=f"uach_{uuid.uuid4().hex[:12]}",
            user_id=user_id,
            achievement_id=achievement_id,
            gym_id=conquista.gym_id,
            unlocked_at=parse_iso_to_naive_utc(quando) if quando else utc_now_naive(),
        )
    )
    return True


async def _process_gamification_op(op, user_id: str, session: AsyncSession) -> SyncedItem | None:
    """Trata `user_level`, `streak` e `achievement`; None se não for uma delas."""
    if op.entity == "user_level":
        await _upsert_user_level(op.data or {}, user_id, session)
    elif op.entity == "streak":
        await _upsert_user_streak(op.data or {}, user_id, session)
    elif op.entity == "achievement":
        if not await _registrar_conquista(op.data or {}, user_id, session):
            return SyncedItem(local_id=op.id, server_id=op.id, status="error")
    elif op.entity == "workout_template":
        server_id = await _upsert_workout_template(op.data or {}, op.id, user_id, session)
        return SyncedItem(local_id=op.id, server_id=server_id, status="ok")
    else:
        return None
    return SyncedItem(local_id=op.id, server_id=op.id, status="ok")


async def _process_create_op(op, user_id: str, session: AsyncSession) -> SyncedItem:
    """Process a 'create' sync operation."""
    if op.entity == "workout_session":
        data = op.data

        # Operação sem campo nenhum não é treino: é cliente com defeito. Antes,
        # os `data.get(..., padrão)` abaixo materializavam uma sessão chamada
        # "Workout", começando agora, com zero exercícios — e devolviam `ok`. O
        # treino fantasma entrava no histórico do usuário e passava a contar em
        # estatística e ranking, sem ninguém ter treinado.
        if not any(data.get(campo) for campo in ("started_at", "name", "exercises", "duration_minutes")):
            return SyncedItem(local_id=op.id, server_id=op.id, status="error")

        requested_id = data.get("id") or op.id

        existing = await session.execute(
            select(WorkoutSessionModel).where(
                WorkoutSessionModel.id == requested_id,
                WorkoutSessionModel.user_id == user_id,
            )
        )
        if existing.scalar_one_or_none() is not None:
            # `create` de um id que já é do próprio usuário é retry de rede, não
            # treino novo: a resposta anterior se perdeu no caminho e o aparelho
            # reenviou. Aqui isso gerava um segundo registro com id sorteado, e o
            # treino duplicado passava a contar em histórico, volume e ranking.
            # Quem edita manda `type=update`; `create` repetido não muda nada.
            return SyncedItem(local_id=op.id, server_id=requested_id, status="ok")

        session_model = WorkoutSessionModel(
            id=requested_id,
            user_id=user_id,
            template_id=data.get("template_id"),
            name=data.get("name", "Workout"),
            started_at=parse_iso_to_naive_utc(data["started_at"]) if data.get("started_at") else utc_now_naive(),
            finished_at=parse_iso_to_naive_utc(data["finished_at"]) if data.get("finished_at") else None,
            duration_minutes=data.get("duration_minutes"),
            total_volume_kg=data.get("total_volume_kg", 0.0),
            notes=data.get("notes"),
            is_synced=True,
        )
        session.add(session_model)
        await session.flush()
        await _replace_session_exercises(
            session_id=session_model.id,
            exercises=data.get("exercises", []),
            db=session,
        )
        return SyncedItem(local_id=op.id, server_id=session_model.id, status="ok")

    gamificacao = await _process_gamification_op(op, user_id, session)
    if gamificacao is not None:
        return gamificacao

    return SyncedItem(local_id=op.id, server_id=op.id, status="error")


def _sessao_como_dict(linha: WorkoutSessionModel) -> dict:
    """O lado do servidor, no mesmo formato que o cliente mandou."""
    return {
        "id": linha.id,
        "name": linha.name,
        "template_id": linha.template_id,
        "started_at": linha.started_at.isoformat(),
        "finished_at": linha.finished_at.isoformat() if linha.finished_at else None,
        "duration_minutes": linha.duration_minutes,
        "total_volume_kg": linha.total_volume_kg,
        "notes": linha.notes,
    }


def _servidor_esta_na_frente(op, atualizado_em: datetime) -> bool:
    """O servidor tem uma versão mais nova do que a que o aparelho editou?

    `local_timestamp` é obrigatório no contrato desde sempre e não era lido em
    lugar nenhum. Sem essa comparação, "last-write-wins" virava "quem chega por
    último vence": o aparelho que passou o dia offline sobrescrevia, ao voltar,
    a edição que outro celular já tinha gravado.

    Relógio ilegível não vira conflito. O horário vem do aparelho e pode chegar
    em qualquer formato; recusar a edição por causa dele deixaria esse aparelho
    sem conseguir sincronizar mais nada.
    """
    try:
        momento_do_aparelho = parse_iso_to_naive_utc(op.local_timestamp)
    except (ValueError, TypeError):
        return False
    return atualizado_em > momento_do_aparelho


async def _process_update_op(
    op,
    user_id: str,
    session: AsyncSession,
    conflitos: list[SyncConflict] | None = None,
) -> SyncedItem:
    """Process an 'update' sync operation."""
    if op.entity != "workout_session":
        gamificacao = await _process_gamification_op(op, user_id, session)
        if gamificacao is not None:
            return gamificacao
        return SyncedItem(local_id=op.id, server_id=op.id, status="error")

    result = await session.execute(
        select(WorkoutSessionModel).where(
            WorkoutSessionModel.id == op.id,
            WorkoutSessionModel.user_id == user_id,
        )
    )
    session_model = result.scalar_one_or_none()
    if session_model is None:
        return SyncedItem(local_id=op.id, server_id=op.id, status="error")

    if _servidor_esta_na_frente(op, session_model.updated_at):
        # Nada é aplicado: o aparelho está editando uma versão que já foi
        # substituída. O contrato tem `status: "conflict"` e a lista
        # `conflicts` justamente para isto — os dois lados vão junto porque é
        # deles que o cliente precisa para resolver em `/sync/resolve`.
        if conflitos is not None:
            conflitos.append(
                SyncConflict(
                    entity=op.entity,
                    id=op.id,
                    local_data=op.data,
                    server_data=_sessao_como_dict(session_model),
                    local_timestamp=op.local_timestamp,
                    server_timestamp=session_model.updated_at.isoformat(),
                )
            )
        return SyncedItem(local_id=op.id, server_id=session_model.id, status="conflict")

    data = op.data
    if "name" in data:
        session_model.name = data["name"]
    if "template_id" in data:
        session_model.template_id = data.get("template_id")
    if "started_at" in data and data["started_at"]:
        session_model.started_at = parse_iso_to_naive_utc(data["started_at"])
    if "finished_at" in data:
        session_model.finished_at = parse_iso_to_naive_utc(data["finished_at"]) if data["finished_at"] else None
    if "duration_minutes" in data:
        session_model.duration_minutes = data.get("duration_minutes")
    if "total_volume_kg" in data:
        session_model.total_volume_kg = data.get("total_volume_kg", 0.0)
    if "notes" in data:
        session_model.notes = data.get("notes")

    session_model.updated_at = utc_now_naive()
    session_model.is_synced = True

    if "exercises" in data and isinstance(data["exercises"], list):
        await _replace_session_exercises(
            session_id=session_model.id,
            exercises=data["exercises"],
            db=session,
        )

    return SyncedItem(local_id=op.id, server_id=session_model.id, status="ok")


async def _process_delete_op(op, user_id: str, session: AsyncSession) -> SyncedItem:
    """Process a 'delete' sync operation."""
    if op.entity != "workout_session":
        return SyncedItem(local_id=op.id, server_id=op.id, status="error")

    result = await session.execute(
        select(WorkoutSessionModel).where(
            WorkoutSessionModel.id == op.id,
            WorkoutSessionModel.user_id == user_id,
        )
    )
    session_model = result.scalar_one_or_none()
    if session_model is None:
        return SyncedItem(local_id=op.id, server_id=op.id, status="error")

    await session.execute(
        delete(WorkoutSessionExerciseModel).where(
            WorkoutSessionExerciseModel.session_id == session_model.id,
        )
    )
    await session.delete(session_model)
    return SyncedItem(local_id=op.id, server_id=op.id, status="ok")


# ── Endpoints ──


@router.post("/push", response_model=SyncPushResponse)
@sync_rate_limit
async def sync_push(
    request: Request,
    response: Response,
    data: SyncPushRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Push local changes to cloud.

    Client sends all operations performed since last sync.
    Server processes each operation and persists to database.
    """
    synced: list[SyncedItem] = []
    conflicts: list[SyncConflict] = []

    for op in data.operations:
        # Savepoint por operação. O `except` abaixo sempre existiu e não
        # bastava: em Postgres, uma violação de chave estrangeira aborta a
        # transação inteira, e toda operação seguinte morria com
        # `PendingRollbackError` — inclusive as boas. O lote inteiro se perdia
        # por causa de um exercício que o aparelho tinha e o servidor não. Em
        # SQLite não aparecia, porque chave estrangeira não é aplicada por
        # padrão e a operação ruim simplesmente entrava.
        try:
            async with session.begin_nested():
                if op.type == "create":
                    result = await _process_create_op(op, user.id, session)
                elif op.type == "update":
                    result = await _process_update_op(op, user.id, session, conflicts)
                elif op.type == "delete":
                    result = await _process_delete_op(op, user.id, session)
                else:
                    result = SyncedItem(local_id=op.id, server_id=op.id, status="error")

            synced.append(result)
        except Exception:
            synced.append(SyncedItem(local_id=op.id, server_id=op.id, status="error"))

    await session.commit()

    return SyncPushResponse(
        synced=synced,
        conflicts=conflicts,
        server_timestamp=_now_iso(),
    )


def _montar_cursor(linha: WorkoutSessionModel) -> str:
    """Ponto exato onde a página parou: instante **e** id.

    Só o instante não basta. Dois treinos gravados no mesmo `updated_at` — o que
    acontece o tempo todo num push em lote — ficariam dos dois lados do corte, e
    o cliente ou receberia o mesmo treino duas vezes ou pularia um.
    """
    bruto = f"{linha.updated_at.isoformat()}|{linha.id}"
    return base64.urlsafe_b64encode(bruto.encode("utf-8")).decode("ascii")


def _ler_cursor(cursor: str | None) -> tuple[datetime, str] | None:
    """Cursor ilegível vira primeira página, não erro.

    Ele é opaco para o cliente e pode chegar truncado por um proxy ou vindo de
    uma versão anterior. Recusar com 400 deixaria o app sem restaurar nada;
    recomeçar do início devolve dados a mais, nunca a menos.
    """
    if not cursor:
        return None
    try:
        bruto = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
        instante, _, identificador = bruto.partition("|")
        if not identificador:
            return None
        return parse_iso_to_naive_utc(instante), identificador
    except (ValueError, TypeError, UnicodeDecodeError, binascii.Error):
        return None


@router.get("/pull", response_model=SyncPullResponse)
@sync_rate_limit
async def sync_pull(
    request: Request,
    response: Response,
    last_sync_at: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=500),
    cursor: str | None = None,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Pull server changes since last sync.

    Returns all entities modified on the server since `last_sync_at`.

    **Sobre `limit`.** Sem ele, a resposta traz o histórico inteiro — que era o
    único comportamento possível antes e continua sendo o padrão, para não
    encurtar em silêncio o restore de um app que ainda não sabe paginar. Quem
    passa `limit` recebe uma página e um `next_cursor`, e `has_more` diz a
    verdade: ele era `False` fixo, um campo do contrato que sempre mentia.

    **Sobre as páginas seguintes.** Modelos, conquistas, sequência e nível vão
    só na primeira página (a que vem sem `cursor`). Repeti-los a cada página
    seria mandar o mesmo dado N vezes; o cliente já os gravou.
    """
    query = select(WorkoutSessionModel).where(
        WorkoutSessionModel.user_id == user.id,
        WorkoutSessionModel.is_synced.is_(True),
    )

    if last_sync_at:
        try:
            since = parse_iso_to_naive_utc(last_sync_at)
            query = query.where(WorkoutSessionModel.updated_at > since)
        except (ValueError, TypeError):
            pass

    ponto = _ler_cursor(cursor)
    if ponto is not None:
        instante, identificador = ponto
        # Escrito por extenso em vez de comparação de tupla: nem todo motor
        # aceita row values, e a ordem aqui precisa valer igual nos dois bancos.
        query = query.where(
            or_(
                WorkoutSessionModel.updated_at < instante,
                and_(
                    WorkoutSessionModel.updated_at == instante,
                    WorkoutSessionModel.id < identificador,
                ),
            )
        )

    query = query.order_by(WorkoutSessionModel.updated_at.desc(), WorkoutSessionModel.id.desc())
    if limit is not None:
        # Um a mais que o pedido: é assim que se sabe que existe página seguinte
        # sem uma segunda consulta de contagem.
        query = query.limit(limit + 1)

    result = await session.execute(query)
    sessions = list(result.scalars().all())

    tem_mais = limit is not None and len(sessions) > limit
    if tem_mais:
        sessions = sessions[:limit]
    proximo_cursor = _montar_cursor(sessions[-1]) if tem_mais and sessions else None

    #: Página seguinte carrega só o que ficou faltando de treino.
    primeira_pagina = ponto is None

    session_ids = [s.id for s in sessions]
    exercises_by_session: dict[str, list[dict]] = {session_id: [] for session_id in session_ids}
    if session_ids:
        exercises_result = await session.execute(
            select(WorkoutSessionExerciseModel).where(WorkoutSessionExerciseModel.session_id.in_(session_ids))
        )
        for exercise in exercises_result.scalars().all():
            exercises_by_session.setdefault(exercise.session_id, []).append(
                {
                    "id": exercise.id,
                    "exercise_id": exercise.exercise_id,
                    "weight_kg": exercise.weight_kg,
                    "reps": exercise.reps,
                    "sets": exercise.sets,
                    "order_index": exercise.order_index,
                    "notes": exercise.notes,
                    "is_completed": exercise.is_completed,
                }
            )

    # Os modelos vinham fixos como lista vazia, apesar de o campo existir no
    # schema e de `CloudRestoreService` no app ler exatamente esta chave —
    # `restoredTemplates` era sempre 0. Quem reinstalava o app recuperava os
    # treinos e perdia todos os modelos.
    # Modelos, conquistas, sequência e nível só na primeira página: o cliente
    # já os gravou, e repeti-los a cada página seria mandar o mesmo dado N
    # vezes — inclusive as consultas que os buscam.
    templates: list = []
    exercises_by_template: dict[str, list[dict]] = {}
    sequencia = None
    nivel = None
    conquistas: list[AchievementSync] = []

    if primeira_pagina:
        templates_query = select(WorkoutTemplateModel).where(WorkoutTemplateModel.user_id == user.id)
        if last_sync_at:
            # Corte inválido não pode derrubar o pull: melhor devolver tudo do que
            # falhar o restore do usuário.
            with contextlib.suppress(ValueError, TypeError):
                templates_query = templates_query.where(
                    WorkoutTemplateModel.updated_at > parse_iso_to_naive_utc(last_sync_at)
                )

        templates_result = await session.execute(templates_query.order_by(WorkoutTemplateModel.updated_at.desc()))
        templates = templates_result.scalars().all()

        template_ids = [t.id for t in templates]
        exercises_by_template: dict[str, list[dict]] = {template_id: [] for template_id in template_ids}
        if template_ids:
            template_exercises = await session.execute(
                select(WorkoutTemplateExerciseModel)
                .where(WorkoutTemplateExerciseModel.template_id.in_(template_ids))
                .order_by(WorkoutTemplateExerciseModel.order_index)
            )
            for exercise in template_exercises.scalars().all():
                exercises_by_template.setdefault(exercise.template_id, []).append(
                    {
                        "id": exercise.id,
                        "exercise_id": exercise.exercise_id,
                        "order_index": exercise.order_index,
                        "default_weight_kg": exercise.default_weight,
                        "default_reps": exercise.default_reps,
                        "default_sets": exercise.default_sets,
                    }
                )

        # `SyncPullResponse` sempre teve os campos `streak` e `level`, e o pull
        # nunca os preenchia: saíam nulos. O `/sync/push` grava a progressão desde
        # a correção da gamificação, e o servidor então guardava o dado sem
        # devolvê-lo pelo caminho que o app usa para restaurar. Quem reinstalava
        # recuperava o histórico e voltava com sequência e nível zerados no
        # aparelho — que era exatamente o problema que a correção do push existia
        # para resolver.
        sequencia = (
            await session.execute(select(UserStreakModel).where(UserStreakModel.user_id == user.id))
        ).scalar_one_or_none()
        nivel = (
            await session.execute(select(UserLevelModel).where(UserLevelModel.user_id == user.id))
        ).scalar_one_or_none()

        # `achievements` era uma lista vazia escrita à mão na resposta. O campo
        # existia no schema desde sempre, o app o lia, e ele nunca trazia nada.
        desbloqueadas = await session.execute(
            select(UserAchievementModel)
            .where(UserAchievementModel.user_id == user.id)
            .order_by(UserAchievementModel.unlocked_at.desc())
        )
        conquistas = [
            AchievementSync(
                achievement_id=linha.achievement_id,
                unlocked_at=linha.unlocked_at.isoformat(),
            )
            for linha in desbloqueadas.scalars().all()
        ]

    return SyncPullResponse(
        streak=(
            {
                "id": sequencia.id,
                "current_streak": sequencia.current_streak,
                "longest_streak": sequencia.longest_streak,
                "last_workout_date": (sequencia.last_workout_date.isoformat() if sequencia.last_workout_date else None),
                "updated_at": sequencia.updated_at.isoformat(),
            }
            if sequencia
            else None
        ),
        level=(
            {
                "id": nivel.id,
                "level": nivel.level,
                "xp": nivel.xp,
                "title": nivel.title,
                "updated_at": nivel.updated_at.isoformat(),
            }
            if nivel
            else None
        ),
        workout_sessions=[
            {
                "id": s.id,
                "name": s.name,
                "started_at": s.started_at.isoformat(),
                "finished_at": s.finished_at.isoformat() if s.finished_at else None,
                "duration_minutes": s.duration_minutes,
                "total_volume_kg": s.total_volume_kg,
                "exercises": exercises_by_session.get(s.id, []),
                "updated_at": s.updated_at.isoformat(),
            }
            for s in sessions
        ],
        workout_templates=[
            {
                "id": t.id,
                "name": t.name,
                "description": t.description,
                "exercises": exercises_by_template.get(t.id, []),
                "created_at": t.created_at.isoformat(),
                "updated_at": t.updated_at.isoformat(),
            }
            for t in templates
        ],
        achievements=conquistas,
        has_more=tem_mais,
        next_cursor=proximo_cursor,
        server_timestamp=_now_iso(),
    )


@router.post("/resolve", response_model=SyncResolveResponse)
@sync_rate_limit
async def sync_resolve(
    request: Request,
    response: Response,
    data: SyncResolveRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Resolve a sync conflict manually."""
    if data.entity != "workout_session":
        return SyncResolveResponse(
            resolved_id=data.id,
            resolution="unsupported",
        )

    result = await session.execute(
        select(WorkoutSessionModel).where(
            WorkoutSessionModel.id == data.id,
            WorkoutSessionModel.user_id == user.id,
        )
    )
    session_model = result.scalar_one_or_none()
    if session_model is None:
        return SyncResolveResponse(
            resolved_id=data.id,
            resolution="not_found",
        )

    if data.resolution in ("local", "custom") and data.custom_data:
        payload = data.custom_data
        if "name" in payload:
            session_model.name = payload["name"]
        if "template_id" in payload:
            session_model.template_id = payload.get("template_id")
        if "started_at" in payload and payload["started_at"]:
            session_model.started_at = parse_iso_to_naive_utc(payload["started_at"])
        if "finished_at" in payload:
            session_model.finished_at = (
                parse_iso_to_naive_utc(payload["finished_at"]) if payload["finished_at"] else None
            )
        if "duration_minutes" in payload:
            session_model.duration_minutes = payload.get("duration_minutes")
        if "total_volume_kg" in payload:
            session_model.total_volume_kg = payload.get("total_volume_kg", 0.0)
        if "notes" in payload:
            session_model.notes = payload.get("notes")
        if "exercises" in payload and isinstance(payload["exercises"], list):
            await _replace_session_exercises(
                session_id=session_model.id,
                exercises=payload["exercises"],
                db=session,
            )

    session_model.updated_at = utc_now_naive()
    await session.commit()

    return SyncResolveResponse(
        resolved_id=data.id,
        resolution=data.resolution,
    )


@router.get("/status")
async def sync_status(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get current sync status for the user."""
    pending = await session.execute(
        select(SyncLogModel).where(
            SyncLogModel.user_id == user.id,
            SyncLogModel.is_synced.is_(False),
        )
    )
    pending_count = len(pending.scalars().all())

    return {
        "success": True,
        "data": {
            "last_sync_at": None,
            "pending_operations": pending_count,
            "sync_enabled": True,
        },
    }
