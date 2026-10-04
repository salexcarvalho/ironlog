"""IronLog API — Endpoints de gamificação do usuário.

`API_PLAN.md` §5.6 especifica `GET /gamification/streak` e
`GET /gamification/level`, e nenhum dos dois existia. Só havia as versões sob
`/management/gamification/*`, que são a visão da academia sobre os alunos.

Os dados já estavam gravados: `user_streaks` e `user_levels` são populadas pelo
`/sync/push` desde que o caminho de gamificação foi ligado. O que faltava era o
jeito de lê-los sem baixar o perfil inteiro.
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
    resposta = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={"operations": operacoes, "last_sync_at": None},
    )
    assert resposta.status_code == 200, resposta.text
    return resposta


def _op(entidade: str, dados: dict) -> dict:
    return {
        "type": "update",
        "entity": entidade,
        "id": f"{entidade}_{uuid.uuid4().hex[:8]}",
        "local_timestamp": "2026-08-24T10:00:00Z",
        "data": dados,
    }


def _streak(client: TestClient, headers: dict) -> dict:
    resposta = client.get("/api/v1/gamification/streak", headers=headers)
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


def _level(client: TestClient, headers: dict) -> dict:
    resposta = client.get("/api/v1/gamification/level", headers=headers)
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


# ── Sequência ──


def test_conta_nova_comeca_zerada(client: TestClient):
    dados = _streak(client, _registrar(client, "GamNovo"))

    assert dados["current_streak"] == 0
    assert dados["longest_streak"] == 0
    assert dados["last_workout_date"] is None


def test_sequencia_sincronizada_aparece(client: TestClient):
    headers = _registrar(client, "GamStreak")
    _push(
        client, headers, [_op("streak", {"current_streak": 9, "longest_streak": 21, "last_workout_date": "2026-08-23"})]
    )

    dados = _streak(client, headers)
    assert dados["current_streak"] == 9
    assert dados["longest_streak"] == 21
    assert dados["last_workout_date"] == "2026-08-23"


def test_resposta_traz_todos_os_campos_da_spec(client: TestClient):
    """§5.6 lista exatamente estes cinco campos."""
    dados = _streak(client, _registrar(client, "GamCampos"))

    assert set(dados) == {
        "current_streak",
        "longest_streak",
        "last_workout_date",
        "weekly_goal",
        "weekly_progress",
    }


def test_meta_semanal_vem_do_perfil(client: TestClient):
    headers = _registrar(client, "GamMeta")
    assert _streak(client, headers)["weekly_goal"] == 4

    resposta = client.patch("/api/v1/users/me", headers=headers, json={"weekly_goal": 6})
    assert resposta.status_code == 200, resposta.text

    assert _streak(client, headers)["weekly_goal"] == 6


def test_progresso_da_semana_conta_os_treinos_sincronizados(client: TestClient):
    from datetime import UTC, datetime

    headers = _registrar(client, "GamProgresso")
    assert _streak(client, headers)["weekly_progress"] == 0

    agora = datetime.now(UTC).isoformat()
    operacoes = []
    for i in range(2):
        sid = f"ws_{uuid.uuid4().hex[:12]}"
        operacoes.append(
            {
                "type": "create",
                "entity": "workout_session",
                "id": sid,
                "local_timestamp": agora,
                "data": {"id": sid, "name": f"Treino {i}", "started_at": agora, "exercises": []},
            }
        )
    _push(client, headers, operacoes)

    assert _streak(client, headers)["weekly_progress"] == 2


def test_sequencia_de_um_usuario_nao_vaza_para_outro(client: TestClient):
    alice = _registrar(client, "GamAlice")
    bob = _registrar(client, "GamBob")
    _push(client, alice, [_op("streak", {"current_streak": 40, "longest_streak": 40})])

    assert _streak(client, bob)["current_streak"] == 0


def test_streak_exige_autenticacao(client: TestClient):
    client.cookies.clear()
    resposta = client.get("/api/v1/gamification/streak")
    assert resposta.status_code in (401, 403), resposta.text


# ── Nível ──


def test_nivel_de_conta_nova(client: TestClient):
    dados = _level(client, _registrar(client, "GamNivelNovo"))

    assert dados["level"] == 1
    assert dados["xp"] == 0
    assert dados["title"] == "Iniciante"


def test_nivel_sincronizado_aparece(client: TestClient):
    headers = _registrar(client, "GamNivel")
    _push(client, headers, [_op("user_level", {"level": 12, "xp": 8400, "title": "Lenda"})])

    dados = _level(client, headers)
    assert dados["level"] == 12
    assert dados["xp"] == 8400
    assert dados["title"] == "Lenda"


def test_nivel_sem_titulo_cai_no_rotulo_padrao(client: TestClient):
    headers = _registrar(client, "GamSemTitulo")
    _push(client, headers, [_op("user_level", {"level": 3, "xp": 700})])

    assert _level(client, headers)["title"] == "Iniciante"


def test_nivel_bate_com_o_que_o_perfil_devolve(client: TestClient):
    """`/users/me` e `/gamification/level` leem a mesma linha.

    Dois números diferentes na mesma tela seriam pior que nenhum.
    """
    headers = _registrar(client, "GamCoerencia")
    _push(client, headers, [_op("user_level", {"level": 7, "xp": 3300, "title": "Veterano"})])

    nivel = _level(client, headers)
    stats = _data(client.get("/api/v1/users/me", headers=headers))["stats"]

    assert nivel["level"] == stats["level"]
    assert nivel["xp"] == stats["xp"]
    assert nivel["title"] == stats["level_title"]


def test_nivel_de_um_usuario_nao_vaza_para_outro(client: TestClient):
    alice = _registrar(client, "GamNivelAlice")
    bob = _registrar(client, "GamNivelBob")
    _push(client, alice, [_op("user_level", {"level": 20, "xp": 99999})])

    assert _level(client, bob)["level"] == 1


def test_level_exige_autenticacao(client: TestClient):
    client.cookies.clear()
    resposta = client.get("/api/v1/gamification/level")
    assert resposta.status_code in (401, 403), resposta.text
