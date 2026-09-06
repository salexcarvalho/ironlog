"""IronLog API — Caminho offline-first de sync.

`app/routers/sync.py` estava em 32% de cobertura: push e pull tinham teste
indireto e a resolução de conflito, nenhum. É o módulo que decide o que
acontece quando o mesmo treino foi editado no celular e no servidor — errar ali
significa apagar treino do usuário, que é o dado que o app inteiro existe para
guardar.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.sync


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _register(client: TestClient, prefix: str) -> dict[str, str]:
    email = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"name": prefix, "email": email, "password": "securePassword123!"},
    )
    assert response.status_code in (200, 201), response.text
    return {"Authorization": f"Bearer {_data(response)['tokens']['access_token']}"}


def _push_session(
    client: TestClient,
    headers: dict[str, str],
    *,
    session_id: str | None = None,
    name: str = "Treino",
    volume: float = 4200.0,
    exercises: list[dict] | None = None,
) -> str:
    session_id = session_id or f"ws_{uuid.uuid4().hex[:12]}"
    now = datetime.now(UTC).isoformat()
    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "create",
                    "entity": "workout_session",
                    "id": session_id,
                    "local_timestamp": now,
                    "data": {
                        "id": session_id,
                        "name": name,
                        "started_at": now,
                        "duration_minutes": 50,
                        "total_volume_kg": volume,
                        "exercises": exercises or [],
                    },
                }
            ],
            "last_sync_at": None,
        },
    )
    assert response.status_code == 200, response.text
    return session_id


def _pull_sessions(client: TestClient, headers: dict[str, str], **params) -> list[dict]:
    response = client.get("/api/v1/sync/pull", headers=headers, params=params)
    assert response.status_code == 200, response.text
    return _data(response).get("workout_sessions", [])


# ── Push ──


def test_push_reports_each_operation(client: TestClient):
    headers = _register(client, "SyncReport")
    session_id = f"ws_{uuid.uuid4().hex[:12]}"
    now = datetime.now(UTC).isoformat()

    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "create",
                    "entity": "workout_session",
                    "id": session_id,
                    "local_timestamp": now,
                    "data": {
                        "id": session_id,
                        "name": "Treino",
                        "started_at": now,
                        "total_volume_kg": 100.0,
                        "exercises": [],
                    },
                }
            ],
            "last_sync_at": None,
        },
    )

    assert response.status_code == 200, response.text
    payload = _data(response)
    assert payload["synced"], "cada operação enviada precisa voltar com um status"
    assert payload["synced"][0]["local_id"] == session_id


def test_create_repetido_e_idempotente(client: TestClient):
    """Reenviar o mesmo `create` (retry de rede) não duplica nem sobrescreve."""
    headers = _register(client, "SyncRetry")
    session_id = _push_session(client, headers, name="Antes", volume=100.0)
    _push_session(client, headers, session_id=session_id, name="Depois", volume=250.0)

    # Filtrar pelo id enviado não prova nada: a duplicata nascia com um id
    # sorteado (`ws_<uuid>`) e sumia do filtro. A contagem tem que ser do total.
    todas = _pull_sessions(client, headers)
    assert len(todas) == 1, f"create repetido duplicou: {[s['id'] for s in todas]}"
    assert todas[0]["id"] == session_id
    assert todas[0]["name"] == "Antes", "create de id existente é retry, não edição — quem edita manda type=update"


def test_update_sobrescreve_a_sessao(client: TestClient):
    headers = _register(client, "SyncUpdate")
    session_id = _push_session(client, headers, name="Antes", volume=100.0)
    now = datetime.now(UTC).isoformat()

    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "update",
                    "entity": "workout_session",
                    "id": session_id,
                    "local_timestamp": now,
                    "data": {
                        "id": session_id,
                        "name": "Depois",
                        "started_at": now,
                        "total_volume_kg": 250.0,
                        "exercises": [],
                    },
                }
            ],
            "last_sync_at": None,
        },
    )
    assert response.status_code == 200, response.text

    sessions = [s for s in _pull_sessions(client, headers) if s["id"] == session_id]
    assert len(sessions) == 1
    assert sessions[0]["name"] == "Depois"
    assert sessions[0]["total_volume_kg"] == 250.0


def test_delete_remove_a_sessao(client: TestClient):
    headers = _register(client, "SyncDelete")
    session_id = _push_session(client, headers)

    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "delete",
                    "entity": "workout_session",
                    "id": session_id,
                    "local_timestamp": datetime.now(UTC).isoformat(),
                    "data": {"id": session_id},
                }
            ],
            "last_sync_at": None,
        },
    )
    assert response.status_code == 200, response.text

    sessions = [s for s in _pull_sessions(client, headers) if s["id"] == session_id]
    assert sessions == [], "o treino apagado no celular tem de sumir do servidor"


def test_push_entity_desconhecida_e_recusada(client: TestClient):
    headers = _register(client, "SyncBadEntity")
    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "create",
                    "entity": "planeta",
                    "id": "x",
                    "local_timestamp": datetime.now(UTC).isoformat(),
                    "data": {},
                }
            ],
            "last_sync_at": None,
        },
    )
    assert response.status_code == 422, response.text


def test_push_com_exercicios_persiste_as_series(client: TestClient):
    headers = _register(client, "SyncSeries")
    session_id = _push_session(
        client,
        headers,
        exercises=[
            {
                "exercise_id": "ex_bench_barbell",
                "weight_kg": 80.0,
                "reps": 8,
                "sets": 4,
                "order_index": 0,
            }
        ],
    )

    detail = [s for s in _pull_sessions(client, headers) if s["id"] == session_id]
    assert detail, "a sessão empurrada tem de voltar no pull"
    assert detail[0].get("exercises"), "as séries não podem se perder no caminho"


# ── Pull ──


def test_pull_filtra_por_last_sync_at(client: TestClient):
    headers = _register(client, "SyncDelta")
    _push_session(client, headers)

    futuro = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    depois = _pull_sessions(client, headers, last_sync_at=futuro)
    assert depois == [], "nada mudou depois de amanhã"

    passado = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    antes = _pull_sessions(client, headers, last_sync_at=passado)
    assert antes, "o que foi gravado agora entra no delta desde ontem"


def test_pull_isola_por_usuario(client: TestClient):
    headers_a = _register(client, "SyncUserA")
    headers_b = _register(client, "SyncUserB")

    session_id = _push_session(client, headers_a)

    do_b = _pull_sessions(client, headers_b)
    assert all(s["id"] != session_id for s in do_b), "treino de um usuário não pode aparecer no pull de outro"


def test_pull_sem_auth_e_recusado(client: TestClient):
    client.cookies.clear()
    response = client.get("/api/v1/sync/pull")
    assert response.status_code in (401, 403)


# ── Status ──


def test_status_reporta_contagem_do_usuario(client: TestClient):
    headers = _register(client, "SyncStatus")
    _push_session(client, headers)

    response = client.get("/api/v1/sync/status", headers=headers)
    assert response.status_code == 200, response.text
    assert _data(response)


# ── Resolve ──


def test_resolve_aplica_custom_data(client: TestClient):
    headers = _register(client, "SyncResolve")
    session_id = _push_session(client, headers, name="Servidor", volume=100.0)

    response = client.post(
        "/api/v1/sync/resolve",
        headers=headers,
        json={
            "entity": "workout_session",
            "id": session_id,
            "resolution": "custom",
            "custom_data": {
                "name": "Resolvido",
                "total_volume_kg": 999.0,
                "notes": "veio do cliente",
            },
        },
    )

    assert response.status_code == 200, response.text
    assert _data(response)["resolution"] == "custom"

    sessions = [s for s in _pull_sessions(client, headers) if s["id"] == session_id]
    assert sessions[0]["name"] == "Resolvido"
    assert sessions[0]["total_volume_kg"] == 999.0


def test_resolve_server_mantem_o_que_esta_gravado(client: TestClient):
    headers = _register(client, "SyncKeepServer")
    session_id = _push_session(client, headers, name="Servidor", volume=100.0)

    response = client.post(
        "/api/v1/sync/resolve",
        headers=headers,
        json={
            "entity": "workout_session",
            "id": session_id,
            "resolution": "server",
            "custom_data": {"name": "Ignorado"},
        },
    )

    assert response.status_code == 200, response.text
    sessions = [s for s in _pull_sessions(client, headers) if s["id"] == session_id]
    assert sessions[0]["name"] == "Servidor", "escolher o servidor não pode aplicar o payload do cliente"


def test_resolve_de_sessao_inexistente(client: TestClient):
    headers = _register(client, "SyncMissing")
    response = client.post(
        "/api/v1/sync/resolve",
        headers=headers,
        json={"entity": "workout_session", "id": "ws_nao_existe", "resolution": "local"},
    )

    assert response.status_code == 200, response.text
    assert _data(response)["resolution"] == "not_found"


def test_resolve_de_entidade_nao_suportada(client: TestClient):
    headers = _register(client, "SyncUnsupported")
    response = client.post(
        "/api/v1/sync/resolve",
        headers=headers,
        json={"entity": "streak", "id": "s1", "resolution": "local"},
    )

    assert response.status_code == 200, response.text
    assert _data(response)["resolution"] == "unsupported"


def test_resolve_nao_alcanca_sessao_de_outro_usuario(client: TestClient):
    headers_a = _register(client, "SyncOwnerA")
    headers_b = _register(client, "SyncOwnerB")
    session_id = _push_session(client, headers_a, name="Do A")

    response = client.post(
        "/api/v1/sync/resolve",
        headers=headers_b,
        json={
            "entity": "workout_session",
            "id": session_id,
            "resolution": "custom",
            "custom_data": {"name": "Sequestrado"},
        },
    )

    assert response.status_code == 200, response.text
    assert _data(response)["resolution"] == "not_found", "o dono é parte da busca; para o B a sessão do A não existe"

    sessions = [s for s in _pull_sessions(client, headers_a) if s["id"] == session_id]
    assert sessions[0]["name"] == "Do A"
