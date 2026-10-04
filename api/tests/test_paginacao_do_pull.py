"""IronLog API — Paginação do `/sync/pull` (`API_PLAN.md` §5).

`SyncPullResponse` declara `has_more` desde o começo. O handler o preenchia com
`False` fixo: um campo do contrato que sempre mente. Quem paginasse por ele
nunca pediria a segunda página — e nunca precisaria, porque o servidor mandava
o histórico inteiro numa resposta só, sem limite.

Isso era suportável enquanto nada subia para a nuvem. Com o `push` ligado no
app, o histórico do usuário passa a crescer de verdade do lado do servidor, e o
`pull` de quem restaura em um celular novo vira uma única resposta com tudo.

Marcador `sync`.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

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


def _enviar(client: TestClient, headers: dict[str, str], quantidade: int) -> None:
    agora = datetime.now(UTC).isoformat()
    operacoes = [
        {
            "type": "create",
            "entity": "workout_session",
            "id": f"ws_pag_{i:03d}_{uuid.uuid4().hex[:6]}",
            "local_timestamp": agora,
            "data": {"name": f"Treino {i}", "started_at": agora, "exercises": []},
        }
        for i in range(quantidade)
    ]
    resposta = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={"operations": operacoes, "last_sync_at": None},
    )
    assert resposta.status_code == 200, resposta.text


def _pull(client: TestClient, headers: dict[str, str], **params):
    resposta = client.get("/api/v1/sync/pull", headers=headers, params=params)
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


def test_sem_limite_o_pull_devolve_tudo_e_has_more_e_falso(client: TestClient):
    """O padrão continua trazendo o histórico inteiro: cliente antigo não muda."""
    headers = _registrar(client, "PullTudo")
    _enviar(client, headers, 7)

    corpo = _pull(client, headers)

    assert len(corpo["workout_sessions"]) == 7
    assert corpo["has_more"] is False


def test_com_limite_o_pull_corta_e_avisa_que_ha_mais(client: TestClient):
    headers = _registrar(client, "PullLimite")
    _enviar(client, headers, 7)

    corpo = _pull(client, headers, limit=3)

    assert len(corpo["workout_sessions"]) == 3
    assert corpo["has_more"] is True, "has_more fixo em False é um campo que mente"
    assert corpo["next_cursor"], "sem cursor não há como pedir a página seguinte"


def test_paginar_ate_o_fim_traz_cada_treino_uma_vez(client: TestClient):
    """Nem repetido nem faltando: é o que decide se o restore fica completo."""
    headers = _registrar(client, "PullPagina")
    _enviar(client, headers, 10)

    vistos: list[str] = []
    cursor = None
    for _ in range(10):  # trava de segurança contra laço infinito
        params = {"limit": 3}
        if cursor:
            params["cursor"] = cursor
        corpo = _pull(client, headers, **params)
        vistos.extend(s["id"] for s in corpo["workout_sessions"])
        cursor = corpo.get("next_cursor")
        if not corpo["has_more"]:
            break

    assert len(vistos) == 10
    assert len(set(vistos)) == 10, f"páginas repetiram treinos: {vistos}"


def test_ultima_pagina_nao_promete_mais_uma(client: TestClient):
    headers = _registrar(client, "PullUltima")
    _enviar(client, headers, 4)

    primeira = _pull(client, headers, limit=4)
    assert primeira["has_more"] is False, "trouxe tudo e mesmo assim pediria outra página"


def test_cursor_invalido_nao_derruba_o_pull(client: TestClient):
    headers = _registrar(client, "PullCursorRuim")
    _enviar(client, headers, 2)

    corpo = _pull(client, headers, limit=10, cursor="isso-nao-e-um-cursor")
    assert len(corpo["workout_sessions"]) == 2, "cursor ilegível vira primeira página, não erro"
