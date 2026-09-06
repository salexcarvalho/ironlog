"""IronLog API — Sincronização de nível e sequência.

`/sync/push` aceitava operações de `streak` — a request de exemplo de
`API_PLAN.md` §5.3 as traz — e devolvia `status: "error"` para todas, porque
só `workout_session` era tratada. `user_level` nem chegava a ser enviado pelo
app. As duas tabelas do lado servidor eram letra morta: `user_levels` nunca
era escrita por nenhum código e não havia tabela de sequência.

O efeito no produto: `/users/me` devolvia nível 1, 0 de XP e 0 de sequência
para todo mundo, com um TODO no lugar da consulta. Quem reinstalava o app ou
trocava de aparelho perdia a progressão inteira.

Estes testes trancam o caminho: o app empurra, a API grava, o perfil lê.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.contract


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _registrar(client: TestClient, prefixo: str) -> dict[str, str]:
    email = f"{prefixo}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return {"Authorization": f"Bearer {_data(resposta)['tokens']['access_token']}"}


def _push(client: TestClient, headers: dict, operacoes: list[dict]):
    return client.post("/api/v1/sync/push", headers=headers, json={"operations": operacoes, "last_sync_at": None})


def _op_level(level: int, xp: int, title: str | None = None, tipo: str = "create") -> dict:
    return {
        "type": tipo,
        "entity": "user_level",
        "id": f"lv_{uuid.uuid4().hex[:12]}",
        "local_timestamp": "2026-08-24T10:00:00Z",
        "data": {"level": level, "xp": xp, "title": title},
    }


def _op_streak(atual: int, recorde: int, ultimo: str | None = None, tipo: str = "update") -> dict:
    return {
        "type": tipo,
        "entity": "streak",
        "id": f"st_{uuid.uuid4().hex[:12]}",
        "local_timestamp": "2026-08-24T10:00:00Z",
        "data": {"current_streak": atual, "longest_streak": recorde, "last_workout_date": ultimo},
    }


def _stats(client: TestClient, headers: dict) -> dict:
    resposta = client.get("/api/v1/users/me", headers=headers)
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["stats"]


# ── Nível ──


def test_nivel_empurrado_e_aceito(client: TestClient):
    """Antes esta operação voltava com status 'error'."""
    headers = _registrar(client, "SyncLevel")
    resposta = _push(client, headers, [_op_level(7, 3400, "Veterano")])

    assert resposta.status_code == 200, resposta.text
    itens = _data(resposta)["synced"]
    assert [i["status"] for i in itens] == ["ok"]


def test_nivel_aparece_no_perfil(client: TestClient):
    """O caminho inteiro: app empurra, API grava, perfil lê."""
    headers = _registrar(client, "SyncLevelPerfil")
    assert _stats(client, headers)["level"] == 1, "conta nova começa no nível 1"

    _push(client, headers, [_op_level(9, 5200, "Mestre")])

    stats = _stats(client, headers)
    assert stats["level"] == 9
    assert stats["xp"] == 5200
    assert stats["level_title"] == "Mestre"


def test_segundo_push_atualiza_o_mesmo_registro(client: TestClient):
    """Cada conta tem um nível: o push é upsert, não insere linha nova."""
    headers = _registrar(client, "SyncLevelUpsert")
    _push(client, headers, [_op_level(3, 900)])
    _push(client, headers, [_op_level(4, 1500)])

    stats = _stats(client, headers)
    assert stats["level"] == 4 and stats["xp"] == 1500


def test_aparelho_atrasado_nao_rebaixa_o_usuario(client: TestClient):
    """Cenário normal de dois aparelhos: o desatualizado sincroniza por último.

    XP só sobe. Aceitar o valor menor apagaria progresso real do usuário.
    """
    headers = _registrar(client, "SyncLevelAtrasado")
    _push(client, headers, [_op_level(8, 4000, "Avançado")])
    _push(client, headers, [_op_level(2, 300, "Iniciante")])

    stats = _stats(client, headers)
    assert stats["xp"] == 4000, "o push atrasado rebaixou o usuário"
    assert stats["level"] == 8


def test_mesmo_xp_e_aceito(client: TestClient):
    """Empate não é regressão — o título pode ter mudado."""
    headers = _registrar(client, "SyncLevelEmpate")
    _push(client, headers, [_op_level(5, 2000, "Antigo")])
    _push(client, headers, [_op_level(5, 2000, "Novo")])

    assert _stats(client, headers)["level_title"] == "Novo"


def test_nivel_sem_titulo_nao_apaga_o_titulo_gravado(client: TestClient):
    headers = _registrar(client, "SyncLevelTitulo")
    _push(client, headers, [_op_level(5, 2000, "Guerreiro")])
    _push(client, headers, [_op_level(6, 2600, None)])

    assert _stats(client, headers)["level_title"] == "Guerreiro"


def test_nivel_com_operacao_de_update_tambem_funciona(client: TestClient):
    """`type` não muda nada aqui: é sempre upsert por usuário."""
    headers = _registrar(client, "SyncLevelUpdate")
    resposta = _push(client, headers, [_op_level(4, 1200, tipo="update")])

    assert _data(resposta)["synced"][0]["status"] == "ok"
    assert _stats(client, headers)["level"] == 4


def test_nivel_com_dados_vazios_nao_estoura(client: TestClient):
    headers = _registrar(client, "SyncLevelVazio")
    resposta = _push(
        client,
        headers,
        [
            {
                "type": "create",
                "entity": "user_level",
                "id": "lv_x",
                "local_timestamp": "2026-08-24T10:00:00Z",
                "data": {},
            }
        ],
    )
    assert resposta.status_code == 200, resposta.text
    assert _stats(client, headers)["level"] == 1


# ── Sequência ──


def test_sequencia_empurrada_e_aceita(client: TestClient):
    headers = _registrar(client, "SyncStreak")
    resposta = _push(client, headers, [_op_streak(12, 20, "2026-08-23")])

    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["synced"][0]["status"] == "ok"


def test_sequencia_aparece_no_perfil(client: TestClient):
    headers = _registrar(client, "SyncStreakPerfil")
    assert _stats(client, headers)["current_streak"] == 0

    _push(client, headers, [_op_streak(12, 20, "2026-08-23")])

    stats = _stats(client, headers)
    assert stats["current_streak"] == 12
    assert stats["longest_streak"] == 20


def test_sequencia_atual_pode_cair(client: TestClient):
    """Perder um dia zera a atual — isso é comportamento correto, não regressão."""
    headers = _registrar(client, "SyncStreakQueda")
    _push(client, headers, [_op_streak(12, 20, "2026-08-23")])
    _push(client, headers, [_op_streak(1, 20, "2026-08-24")])

    assert _stats(client, headers)["current_streak"] == 1


def test_recorde_nunca_diminui(client: TestClient):
    """O recorde é histórico. Um aparelho atrasado não pode apagá-lo."""
    headers = _registrar(client, "SyncStreakRecorde")
    _push(client, headers, [_op_streak(30, 30, "2026-08-23")])
    _push(client, headers, [_op_streak(2, 5, "2026-08-24")])

    assert _stats(client, headers)["longest_streak"] == 30


def test_recorde_sobe_junto_com_a_atual(client: TestClient):
    """Se a atual passa o recorde antigo, o recorde acompanha mesmo sem vir no payload."""
    headers = _registrar(client, "SyncStreakNovoRecorde")
    _push(client, headers, [_op_streak(40, 0, "2026-08-24")])

    assert _stats(client, headers)["longest_streak"] == 40


def test_data_invalida_nao_derruba_o_push(client: TestClient):
    headers = _registrar(client, "SyncStreakData")
    resposta = _push(client, headers, [_op_streak(3, 5, "não é uma data")])

    assert resposta.status_code == 200, resposta.text
    assert _stats(client, headers)["current_streak"] == 3


def test_sequencia_sem_data_e_aceita(client: TestClient):
    headers = _registrar(client, "SyncStreakSemData")
    resposta = _push(client, headers, [_op_streak(4, 6, None)])
    assert _data(resposta)["synced"][0]["status"] == "ok"


# ── Isolamento e forma ──


def test_gamificacao_de_um_usuario_nao_vaza_para_outro(client: TestClient):
    """O `user_id` vem do token, nunca do payload."""
    alice = _registrar(client, "SyncGamAlice")
    bob = _registrar(client, "SyncGamBob")

    _push(client, alice, [_op_level(10, 9000, "Lenda"), _op_streak(50, 60, "2026-08-24")])

    stats_bob = _stats(client, bob)
    assert stats_bob["level"] == 1
    assert stats_bob["xp"] == 0
    assert stats_bob["current_streak"] == 0


def test_entidade_desconhecida_e_recusada_na_validacao(client: TestClient):
    """Contraprova: aceitar `streak` e `user_level` não abriu a porta para tudo.

    O corte é no `Literal` do schema, antes do handler — o cliente recebe 422
    dizendo quais entidades existem, em vez de um 200 com erro escondido item
    a item.
    """
    headers = _registrar(client, "SyncDesconhecida")
    resposta = _push(
        client,
        headers,
        [
            {
                "type": "create",
                "entity": "entidade_inexistente",
                "id": "x_1",
                "local_timestamp": "2026-08-24T10:00:00Z",
                "data": {},
            }
        ],
    )
    assert resposta.status_code == 422, resposta.text
    assert resposta.json()["error"]["code"] == "VALIDATION_ERROR"


def test_push_misto_grava_as_tres_entidades(client: TestClient):
    """O payload real do app manda sessão, nível e sequência juntos."""
    headers = _registrar(client, "SyncMisto")
    sessao_id = f"ws_{uuid.uuid4().hex[:12]}"
    resposta = _push(
        client,
        headers,
        [
            {
                "type": "create",
                "entity": "workout_session",
                "id": sessao_id,
                "local_timestamp": "2026-08-24T10:00:00Z",
                "data": {
                    "id": sessao_id,
                    "name": "Treino A",
                    "started_at": "2026-08-24T10:00:00Z",
                    "duration_minutes": 50,
                    "total_volume_kg": 2400,
                    "exercises": [],
                },
            },
            _op_level(6, 2800, "Forte"),
            _op_streak(9, 15, "2026-08-24"),
        ],
    )

    assert resposta.status_code == 200, resposta.text
    assert [i["status"] for i in _data(resposta)["synced"]] == ["ok", "ok", "ok"]

    stats = _stats(client, headers)
    assert stats["total_workouts"] == 1
    assert stats["level"] == 6
    assert stats["current_streak"] == 9


def test_sync_exige_autenticacao(client: TestClient):
    client.cookies.clear()
    resposta = client.post("/api/v1/sync/push", json={"operations": [_op_level(5, 100)], "last_sync_at": None})
    assert resposta.status_code in (401, 403), resposta.text


# ── Modelos de treino ──
#
# `workout_template` já constava no `Literal` do schema, então passava na
# validação — e o handler devolvia `status: "error"` por só tratar
# `workout_session`. Como o app olha apenas o HTTP 200, ele reportava
# "N modelos sincronizados" para modelos que nunca saíram do aparelho.


def _op_template(nome: str, exercicios: list[dict] | None = None, template_id: str | None = None) -> dict:
    tid = template_id or f"wt_{uuid.uuid4().hex[:12]}"
    return {
        "type": "create",
        "entity": "workout_template",
        "id": tid,
        "local_timestamp": "2026-08-24T10:00:00Z",
        "data": {"id": tid, "name": nome, "description": "Do app", "exercises": exercicios or []},
    }


def _templates(client: TestClient, headers: dict) -> list[dict]:
    """Lê os modelos pelo `/sync/pull` — é como o app os recupera.

    Não existe rota de usuário para listar modelos: `/management/workout-templates`
    é a superfície da academia. O caminho de volta para o app é o pull, e ele
    devolvia `workout_templates: []` fixo.
    """
    resposta = client.get("/api/v1/sync/pull", headers=headers)
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["workout_templates"]


def test_modelo_empurrado_e_aceito(client: TestClient):
    headers = _registrar(client, "SyncTpl")
    resposta = _push(client, headers, [_op_template("Peito e tríceps")])

    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["synced"][0]["status"] == "ok", "o modelo era descartado com status de erro"


def test_modelo_empurrado_aparece_na_listagem(client: TestClient):
    headers = _registrar(client, "SyncTplLista")
    antes = len(_templates(client, headers))

    _push(client, headers, [_op_template("Costas e bíceps")])

    nomes = [t["name"] for t in _templates(client, headers)]
    assert len(nomes) == antes + 1
    assert "Costas e bíceps" in nomes


def test_modelo_leva_os_exercicios_junto(client: TestClient):
    headers = _registrar(client, "SyncTplEx")
    op = _op_template(
        "Pernas",
        [
            {"exercise_id": "ex_squat_barbell", "order_index": 0, "default_reps": 10, "default_sets": 4},
            {"exercise_id": "ex_leg_press", "order_index": 1, "default_reps": 12, "default_sets": 3},
        ],
    )
    resposta = _push(client, headers, [op])
    assert _data(resposta)["synced"][0]["status"] == "ok", resposta.text

    modelo = next(t for t in _templates(client, headers) if t["name"] == "Pernas")
    assert [e["exercise_id"] for e in modelo["exercises"]] == ["ex_squat_barbell", "ex_leg_press"]
    assert modelo["exercises"][0]["default_sets"] == 4


def test_reenviar_o_mesmo_modelo_nao_duplica(client: TestClient):
    """O app reenvia tudo a cada push; sem upsert isso viraria lixo acumulado."""
    headers = _registrar(client, "SyncTplDup")
    tid = f"wt_{uuid.uuid4().hex[:12]}"

    _push(client, headers, [_op_template("Full body", template_id=tid)])
    _push(client, headers, [_op_template("Full body renomeado", template_id=tid)])

    modelos = [t for t in _templates(client, headers) if t["id"] == tid]
    assert len(modelos) == 1
    assert modelos[0]["name"] == "Full body renomeado"


def test_reenvio_substitui_os_exercicios_em_vez_de_somar(client: TestClient):
    headers = _registrar(client, "SyncTplEx2")
    tid = f"wt_{uuid.uuid4().hex[:12]}"

    _push(client, headers, [_op_template("A", [{"exercise_id": "ex_squat_barbell", "order_index": 0}], tid)])
    _push(client, headers, [_op_template("A", [{"exercise_id": "ex_leg_press", "order_index": 0}], tid)])

    modelo = next(t for t in _templates(client, headers) if t["id"] == tid)
    assert [e["exercise_id"] for e in modelo["exercises"]] == ["ex_leg_press"]


def test_modelo_de_um_usuario_nao_aparece_para_outro(client: TestClient):
    alice = _registrar(client, "SyncTplAlice")
    bob = _registrar(client, "SyncTplBob")

    _push(client, alice, [_op_template("Segredo da Alice")])

    assert "Segredo da Alice" not in [t["name"] for t in _templates(client, bob)]


def test_modelo_sem_nome_recebe_rotulo_padrao(client: TestClient):
    headers = _registrar(client, "SyncTplSemNome")
    tid = f"wt_{uuid.uuid4().hex[:12]}"
    resposta = _push(
        client,
        headers,
        [
            {
                "type": "create",
                "entity": "workout_template",
                "id": tid,
                "local_timestamp": "2026-08-24T10:00:00Z",
                "data": {"id": tid, "exercises": []},
            }
        ],
    )
    assert _data(resposta)["synced"][0]["status"] == "ok", resposta.text


def test_exercicio_inexistente_nao_derruba_o_push_inteiro(client: TestClient):
    """Um modelo ruim não pode levar junto os outros itens do mesmo push."""
    headers = _registrar(client, "SyncTplRuim")
    resposta = _push(
        client,
        headers,
        [
            _op_template("Bom", [{"exercise_id": "ex_squat_barbell", "order_index": 0}]),
            _op_template("Ruim", [{"exercise_id": "ex_nao_existe_mesmo", "order_index": 0}]),
            _op_level(3, 500),
        ],
    )
    assert resposta.status_code == 200, resposta.text
    status = [i["status"] for i in _data(resposta)["synced"]]
    assert status[0] == "ok", "o modelo válido tem de passar"
    assert status[2] == "ok", "o nível não pode ser vítima do modelo ruim"


# ── O contrato que o app lê ──


def test_push_devolve_synced_com_status_e_carimbo(client: TestClient):
    """O app precisa destes três campos, e nenhum teste os fixava.

    `CloudSyncService` do app usa a resposta para três decisões: contar o que
    foi realmente aceito (`synced[].status`), contar conflito (`conflicts`) e
    marcar o corte do próximo `pull` (`server_timestamp`). Enquanto isso não
    era verificado, o app lia `conflicts` do topo do envelope — sempre nulo —
    e carimbava o corte com o relógio do próprio aparelho.

    A resposta chega envelopada em `{success, data, meta}`; `_data` desembrulha
    exatamente como o app passou a fazer.
    """
    headers = _registrar(client, "ContratoPush")
    resposta = _push(
        client,
        headers,
        [
            {
                "type": "update",
                "entity": "user_level",
                "id": f"lv_{uuid.uuid4().hex[:8]}",
                "data": {"level": 2, "xp": 300},
                "local_timestamp": "2026-08-24T10:00:00Z",
            }
        ],
    )

    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)

    assert isinstance(corpo["synced"], list) and corpo["synced"]
    item = corpo["synced"][0]
    assert set(item) >= {"local_id", "server_id", "status"}
    assert item["status"] in ("ok", "conflict", "error")

    assert isinstance(corpo["conflicts"], list)
    assert corpo["server_timestamp"], "o app usa este carimbo como corte do próximo pull"


def test_operacao_recusada_vem_marcada_e_nao_silenciosa(client: TestClient):
    """O que falha no processamento volta como `error`, com o id de volta.

    É o que permite ao app saber o que ficou para trás. Se viesse 200 sem
    detalhe, o aparelho marcaria como enviado e o dado nunca subiria — que era
    exatamente o defeito do lado do app.

    O caso usado aqui já foi pior: `data` vazio devolvia `ok` e materializava
    uma sessão chamada "Workout", começando na hora do servidor e sem exercício
    nenhum. O treino fantasma entrava no histórico e contava em estatística e
    ranking.
    """
    headers = _registrar(client, "ContratoRecusa")
    identificador = f"ws_{uuid.uuid4().hex[:8]}"
    resposta = _push(
        client,
        headers,
        [
            {
                "type": "create",
                "entity": "workout_session",
                "id": identificador,
                "data": {},  # sem os campos obrigatórios da sessão
                "local_timestamp": "2026-08-24T10:00:00Z",
            }
        ],
    )

    assert resposta.status_code == 200, resposta.text
    item = _data(resposta)["synced"][0]
    assert item["status"] == "error"
    assert item["local_id"] == identificador


def test_entidade_desconhecida_derruba_o_lote_inteiro(client: TestClient):
    """Documenta um risco de compatibilidade, não um acerto.

    `entity` é um `Literal`, então o Pydantic recusa a requisição inteira com
    422 antes de qualquer operação ser processada. Um aparelho com versão nova
    do app, enviando uma entidade que o servidor ainda não conhece, não
    sincroniza **nada** — nem as operações válidas do mesmo lote. Em app móvel,
    onde as versões convivem por semanas, isso é uma parada total de
    sincronização para quem atualizou.

    O teste fixa o comportamento de hoje para que a mudança seja deliberada:
    tratar entidade desconhecida como `status: "error"` por item deixaria o
    resto do lote passar.
    """
    headers = _registrar(client, "ContratoLote")
    valida = {
        "type": "update",
        "entity": "user_level",
        "id": f"lv_{uuid.uuid4().hex[:8]}",
        "data": {"level": 5, "xp": 900},
        "local_timestamp": "2026-08-24T10:00:00Z",
    }
    desconhecida = {
        "type": "create",
        "entity": "entidade_de_versao_futura",
        "id": f"xx_{uuid.uuid4().hex[:8]}",
        "data": {},
        "local_timestamp": "2026-08-24T10:00:00Z",
    }

    resposta = _push(client, headers, [valida, desconhecida])

    assert resposta.status_code == 422, resposta.text
    perfil = client.get("/api/v1/users/me", headers=headers)
    assert _data(perfil)["stats"]["level"] == 1, "a operação válida do lote também não passou"


def test_sessao_vazia_nao_entra_no_historico(client: TestClient):
    """O treino fantasma contava em estatística e ranking.

    `data: {}` caía nos valores padrão (`name="Workout"`, `started_at=agora`) e
    virava sessão de verdade no histórico de quem nunca treinou.
    """
    headers = _registrar(client, "Fantasma")
    antes = _stats(client, headers)["total_workouts"]

    _push(
        client,
        headers,
        [
            {
                "type": "create",
                "entity": "workout_session",
                "id": f"ws_{uuid.uuid4().hex[:8]}",
                "data": {},
                "local_timestamp": "2026-08-24T10:00:00Z",
            }
        ],
    )

    assert _stats(client, headers)["total_workouts"] == antes


def test_pull_devolve_a_progressao_que_o_push_gravou(client: TestClient):
    """Fecha o ciclo: empurra, reinstala, restaura.

    `SyncPullResponse` sempre teve `streak` e `level`, e o pull nunca os
    preenchia — saíam nulos. O servidor guardava a progressão e não a devolvia
    pelo caminho que o app usa para restaurar, então quem reinstalava
    recuperava o histórico e voltava com sequência e nível zerados. Era o mesmo
    problema que a correção do push existia para resolver, um passo adiante.
    """
    headers = _registrar(client, "PullProgressao")
    _push(
        client,
        headers,
        [
            {
                "type": "update",
                "entity": "user_level",
                "id": f"lv_{uuid.uuid4().hex[:8]}",
                "data": {"level": 7, "xp": 4200, "title": "Veterano"},
                "local_timestamp": "2026-08-24T10:00:00Z",
            },
            {
                "type": "update",
                "entity": "streak",
                "id": f"st_{uuid.uuid4().hex[:8]}",
                "data": {"current_streak": 12, "longest_streak": 30, "last_workout_date": "2026-08-24"},
                "local_timestamp": "2026-08-24T10:00:00Z",
            },
        ],
    )

    resposta = client.get("/api/v1/sync/pull", headers=headers)
    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)

    assert corpo["level"] is not None, "o app restaura daqui; nulo zera o nível de quem reinstalou"
    assert corpo["level"]["level"] == 7
    assert corpo["level"]["xp"] == 4200

    assert corpo["streak"] is not None
    assert corpo["streak"]["current_streak"] == 12
    assert corpo["streak"]["longest_streak"] == 30
    assert corpo["streak"]["last_workout_date"] == "2026-08-24"


def test_pull_de_quem_nunca_treinou_nao_inventa_progressao(client: TestClient):
    """Nulo aqui é a resposta certa — o app não deve sobrescrever com zeros."""
    headers = _registrar(client, "PullVazio")

    corpo = _data(client.get("/api/v1/sync/pull", headers=headers))

    assert corpo["level"] is None
    assert corpo["streak"] is None
