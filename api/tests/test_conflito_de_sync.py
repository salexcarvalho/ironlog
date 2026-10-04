"""IronLog API — Detecção de conflito no `/sync/push` (`API_PLAN.md` §5).

O módulo de sync declara no cabeçalho "last-write-wins with conflict detection".
Não havia detecção nenhuma: `conflicts` era uma lista vazia criada no começo do
handler e devolvida intacta, `SyncedItem.status` aceitava `"conflict"` e nada o
produzia, e `local_timestamp` — obrigatório no contrato desde sempre — não era
lido em lugar nenhum.

O efeito não é cosmético. Dois aparelhos na mesma conta: o primeiro edita o
treino às 10h e sincroniza; o segundo, offline desde as 8h, sincroniza às 11h
com a versão das 8h. O `update` sobrescrevia sem olhar, e a edição das 10h
sumia. "Last-write-wins" era, na prática, "quem chega por último vence" — não
quem tem o dado mais recente.

O outro lado disso já existia parado no app: `SyncConflictResolver` e
`CloudSyncService.resolveConflict`, sem nenhum chamador, à espera de um servidor
que apontasse conflitos.

Marcador `sync`.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.sync


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(resposta):
    corpo = resposta.json()
    return corpo["data"] if isinstance(corpo, dict) and "data" in corpo else corpo


def _registrar(client: TestClient, nome: str) -> dict[str, str]:
    email = f"{nome.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": nome, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return {"Authorization": f"Bearer {_data(resposta)['tokens']['access_token']}"}


def _push(client: TestClient, headers, operacao: dict):
    resposta = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={"operations": [operacao], "last_sync_at": None},
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


def _criar(client: TestClient, headers, nome: str) -> str:
    agora = datetime.now(UTC).isoformat()
    identificador = f"ws_{uuid.uuid4().hex[:10]}"
    _push(
        client,
        headers,
        {
            "type": "create",
            "entity": "workout_session",
            "id": identificador,
            "local_timestamp": agora,
            "data": {"name": nome, "started_at": agora, "exercises": []},
        },
    )
    return identificador


def _editar(client: TestClient, headers, identificador: str, nome: str, quando: datetime):
    return _push(
        client,
        headers,
        {
            "type": "update",
            "entity": "workout_session",
            "id": identificador,
            "local_timestamp": quando.isoformat(),
            "data": {"name": nome},
        },
    )


def _nome_no_servidor(client: TestClient, headers, identificador: str) -> str:
    corpo = _data(client.get("/api/v1/sync/pull", headers=headers))
    sessao = next(s for s in corpo["workout_sessions"] if s["id"] == identificador)
    return sessao["name"]


def test_edicao_antiga_nao_apaga_a_mais_recente(client: TestClient):
    """O aparelho atrasado que sincroniza por último não pode vencer."""
    headers = _registrar(client, "ConflitoAtrasado")
    identificador = _criar(client, headers, "Original")

    agora = datetime.now(UTC)
    _editar(client, headers, identificador, "Editado no celular novo", agora)
    resposta = _editar(client, headers, identificador, "Editado no celular atrasado", agora - timedelta(hours=2))

    assert _nome_no_servidor(client, headers, identificador) == "Editado no celular novo"
    assert resposta["synced"][0]["status"] == "conflict"


def test_conflito_vem_descrito_com_os_dois_lados(client: TestClient):
    """`conflicts` existia no contrato e voltava sempre vazio."""
    headers = _registrar(client, "ConflitoDescrito")
    identificador = _criar(client, headers, "Original")

    agora = datetime.now(UTC)
    _editar(client, headers, identificador, "Servidor", agora)
    resposta = _editar(client, headers, identificador, "Aparelho", agora - timedelta(hours=2))

    assert len(resposta["conflicts"]) == 1, "sem os dois lados o app não tem como resolver"
    conflito = resposta["conflicts"][0]
    assert conflito["id"] == identificador
    assert conflito["entity"] == "workout_session"
    assert conflito["local_data"]["name"] == "Aparelho"
    assert conflito["server_data"]["name"] == "Servidor"
    assert conflito["local_timestamp"] and conflito["server_timestamp"]


def test_edicao_mais_nova_e_aplicada(client: TestClient):
    """O caminho normal continua igual: mais recente entra."""
    headers = _registrar(client, "ConflitoNormal")
    identificador = _criar(client, headers, "Original")

    resposta = _editar(
        client,
        headers,
        identificador,
        "Editado agora",
        datetime.now(UTC) + timedelta(seconds=5),
    )

    assert resposta["synced"][0]["status"] == "ok"
    assert resposta["conflicts"] == []
    assert _nome_no_servidor(client, headers, identificador) == "Editado agora"


def test_timestamp_ilegivel_nao_bloqueia_a_edicao(client: TestClient):
    """Relógio ilegível não vira conflito: recusar travaria o aparelho."""
    headers = _registrar(client, "ConflitoRelogioRuim")
    identificador = _criar(client, headers, "Original")

    resposta = _push(
        client,
        headers,
        {
            "type": "update",
            "entity": "workout_session",
            "id": identificador,
            "local_timestamp": "ontem de tarde",
            "data": {"name": "Editado"},
        },
    )

    assert resposta["synced"][0]["status"] == "ok"
    assert _nome_no_servidor(client, headers, identificador) == "Editado"
