"""IronLog API — Conquistas do usuário (`API_PLAN.md` §5.6).

A rota `GET /gamification/achievements` não existia, e o motivo registrado era
"catálogo não definido". O catálogo existia: `gym_achievements`, que a tela de
gestão do dashboard já edita. O que faltava era onde gravar o desbloqueio.

Dois defeitos apareceram junto, no caminho de sincronização:

- `SyncOperation.entity` já aceitava `"achievement"`, mas a operação caía no
  `else` e voltava como `status: "error"` — conquista desbloqueada no aparelho
  nunca chegava ao servidor.
- `SyncPullResponse.achievements` era uma lista vazia escrita à mão na
  resposta. O campo existia no schema, o app o lia, e nunca trazia nada.

Os três se resolvem com a mesma tabela (migration 021), e estes testes cobrem o
ciclo inteiro: desbloqueia pelo push, aparece na rota, volta pelo pull.

Marcadores `tenant` e `sync`.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.tenant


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


def _com_academia(client: TestClient, headers: dict[str, str]) -> dict[str, str]:
    resposta = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Academia Conquista", "slug": f"cq-{uuid.uuid4().hex[:8]}"},
    )
    assert resposta.status_code == 200, resposta.text
    return {**headers, "X-Gym-Id": _data(resposta)["id"]}


def _criar_conquista(client: TestClient, headers: dict[str, str], nome: str) -> dict:
    resposta = client.post(
        "/api/v1/management/gamification/achievements",
        headers=headers,
        json={"name": nome, "description": f"{nome} — descrição", "xp_reward": 75, "category": "geral"},
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


def _push_de_conquista(client: TestClient, headers: dict[str, str], achievement_id: str, quando: str):
    return client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "id": f"ach_{uuid.uuid4().hex[:10]}",
                    "entity": "achievement",
                    "type": "create",
                    "local_timestamp": quando,
                    "data": {"achievement_id": achievement_id, "unlocked_at": quando},
                }
            ]
        },
    )


@pytest.fixture(scope="module")
def dono(client: TestClient) -> dict[str, str]:
    return _com_academia(client, _registrar(client, "DonoConquista"))


def test_a_rota_lista_o_catalogo_da_academia(client: TestClient, dono):
    conquista = _criar_conquista(client, dono, f"Primeiro treino {uuid.uuid4().hex[:6]}")

    resposta = client.get("/api/v1/gamification/achievements", headers=dono)
    assert resposta.status_code == 200, resposta.text

    encontrada = next((c for c in _data(resposta) if c["id"] == conquista["id"]), None)
    assert encontrada is not None, "a conquista cadastrada pela gestão não apareceu para o aluno"
    assert encontrada["unlocked"] is False
    assert encontrada["unlocked_at"] is None
    assert encontrada["xp_reward"] == 75


@pytest.mark.sync
def test_push_de_conquista_deixou_de_responder_erro(client: TestClient, dono):
    """A entidade era aceita pelo schema e recusada pelo handler."""
    conquista = _criar_conquista(client, dono, f"Push {uuid.uuid4().hex[:6]}")

    resposta = _push_de_conquista(client, dono, conquista["id"], "2026-03-10T08:00:00")
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["synced"][0]["status"] == "ok", resposta.text


@pytest.mark.sync
def test_o_ciclo_completo_push_rota_pull(client: TestClient, dono):
    """Desbloqueia pelo push, aparece na rota, volta pelo pull."""
    conquista = _criar_conquista(client, dono, f"Ciclo {uuid.uuid4().hex[:6]}")
    _push_de_conquista(client, dono, conquista["id"], "2026-03-11T09:30:00")

    listagem = _data(client.get("/api/v1/gamification/achievements", headers=dono))
    marcada = next(c for c in listagem if c["id"] == conquista["id"])
    assert marcada["unlocked"] is True
    assert marcada["unlocked_at"] is not None

    pull = client.get("/api/v1/sync/pull", headers=dono)
    assert pull.status_code == 200, pull.text
    devolvidas = {c["achievement_id"] for c in _data(pull)["achievements"]}
    assert conquista["id"] in devolvidas, "o pull continuava devolvendo lista vazia"


@pytest.mark.sync
def test_desbloquear_de_novo_nao_e_erro_nem_duplica(client: TestClient, dono):
    """O app reenvia o lote quando a rede cai."""
    conquista = _criar_conquista(client, dono, f"Repetido {uuid.uuid4().hex[:6]}")
    _push_de_conquista(client, dono, conquista["id"], "2026-03-12T07:00:00")
    segunda = _push_de_conquista(client, dono, conquista["id"], "2026-03-12T07:00:00")

    assert _data(segunda)["synced"][0]["status"] == "ok", segunda.text

    pull = _data(client.get("/api/v1/sync/pull", headers=dono))
    vezes = [c for c in pull["achievements"] if c["achievement_id"] == conquista["id"]]
    assert len(vezes) == 1, f"conquista duplicada no pull: {vezes}"


@pytest.mark.sync
def test_conquista_inexistente_continua_sendo_erro(client: TestClient, dono):
    """Aceitar id qualquer gravaria desbloqueio de conquista que não existe."""
    resposta = _push_de_conquista(client, dono, "ach_naoexiste", "2026-03-13T07:00:00")
    assert _data(resposta)["synced"][0]["status"] == "error", resposta.text


def test_desligada_some_para_quem_nao_tem_e_fica_para_quem_tem(client: TestClient, dono):
    """Apagar da tela de quem já desbloqueou apagaria um fato."""
    nao_tem = _criar_conquista(client, dono, f"Some {uuid.uuid4().hex[:6]}")
    ja_tem = _criar_conquista(client, dono, f"Fica {uuid.uuid4().hex[:6]}")
    _push_de_conquista(client, dono, ja_tem["id"], "2026-03-14T07:00:00")

    for conquista in (nao_tem, ja_tem):
        resposta = client.patch(
            f"/api/v1/management/gamification/achievements/{conquista['id']}",
            headers=dono,
            json={"is_active": False},
        )
        assert resposta.status_code == 200, resposta.text

    ids = {c["id"] for c in _data(client.get("/api/v1/gamification/achievements", headers=dono))}
    assert nao_tem["id"] not in ids
    assert ja_tem["id"] in ids


@pytest.mark.tenant
def test_conquista_de_outra_academia_nao_aparece(client: TestClient, dono):
    conquista = _criar_conquista(client, dono, f"Isolada {uuid.uuid4().hex[:6]}")
    vizinho = _com_academia(client, _registrar(client, "AlunoVizinhoCq"))

    ids = {c["id"] for c in _data(client.get("/api/v1/gamification/achievements", headers=vizinho))}
    assert conquista["id"] not in ids


def test_rota_de_conquista_exige_credencial():
    with TestClient(app) as anonimo:
        resposta = anonimo.get("/api/v1/gamification/achievements")
    assert resposta.status_code in (401, 403), resposta.status_code
