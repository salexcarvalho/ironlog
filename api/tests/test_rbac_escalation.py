"""IronLog API — Escalada de privilégio na matriz de permissões.

A matriz padrão (`app/core/seed_permissions.py`) concede `permissions:write` ao
papel `manager`. Duas rotas escrevem na tabela de permissões:

- `PUT /management/permissions/matrix` — tem um segundo gate:
  `if tenant_ctx.role != "owner": 403`.
- `POST /management/permissions` — **não tinha**. Validava só o papel do corpo.

Com isso, um manager criava a linha que quisesse, para o papel que quisesse,
inclusive concedendo a si mesmo o que a matriz reserva ao dono. As duas rotas
escrevem a mesma tabela e discordavam sobre quem pode.

`.claude/rules.md` trata isolamento e RBAC como invioláveis, e `SPECS.md` §4.7
marca `rbac` como bloqueador de release.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.rbac


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _registrar(client: TestClient, prefixo: str) -> tuple[dict[str, str], str]:
    email = f"{prefixo}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    dados = _data(resposta)
    return {"Authorization": f"Bearer {dados['tokens']['access_token']}"}, dados["user"]["id"]


def _vincular(user_id: str, gym_id: str, papel: str) -> None:
    """Cria a associação direto no banco — não há rota para adicionar membro."""
    from app.core.database import async_session_factory
    from app.models.gym import GymMembershipModel
    from tests.conftest import run_async

    async def _inserir():
        async with async_session_factory() as sessao:
            sessao.add(
                GymMembershipModel(
                    id=f"gm_{uuid.uuid4().hex[:12]}",
                    user_id=user_id,
                    gym_id=gym_id,
                    role=papel,
                )
            )
            await sessao.commit()

    run_async(_inserir())


@pytest.fixture(scope="module")
def academia(client: TestClient) -> dict:
    dono, dono_id = _registrar(client, "EscDono")
    slug = f"escalada-{uuid.uuid4().hex[:8]}"
    resposta = client.post(
        "/api/v1/management/gyms",
        headers=dono,
        params={"name": "Academia Escalada", "slug": slug},
    )
    assert resposta.status_code == 200, resposta.text
    gym_id = _data(resposta)["id"]

    gerente, gerente_id = _registrar(client, "EscGerente")
    _vincular(gerente_id, gym_id, "manager")

    return {
        "gym_id": gym_id,
        "dono": {**dono, "X-Gym-Id": gym_id},
        "gerente": {**gerente, "X-Gym-Id": gym_id},
        "dono_id": dono_id,
    }


def _criar_permissao(client: TestClient, headers: dict, papel: str, recurso: str, acao: str):
    return client.post(
        "/api/v1/management/permissions",
        headers=headers,
        json={"role": papel, "resource": recurso, "action": acao},
    )


# ── Escalada ──


def test_gerente_nao_concede_permissao_a_si_mesmo(client: TestClient, academia):
    """O caminho da escalada: manager tem `permissions:write` na matriz.

    Sem o gate de papel, ele criava a linha que quisesse — inclusive
    `manager:members:delete`, que a matriz reserva ao dono — e passava a poder
    remover alunos.
    """
    resposta = _criar_permissao(client, academia["gerente"], "manager", "members", "delete")

    assert resposta.status_code == 403, resposta.text


def test_gerente_nao_concede_permissao_ao_papel_de_dono(client: TestClient, academia):
    resposta = _criar_permissao(client, academia["gerente"], "owner", "qualquer", "write")

    assert resposta.status_code == 403, resposta.text


def test_gerente_nao_remove_permissao(client: TestClient, academia):
    """Remover também altera a matriz: rebaixar o dono é o inverso da escalada."""
    listagem = client.get("/api/v1/management/permissions", headers=academia["gerente"])
    if listagem.status_code != 200:
        pytest.skip(f"listagem indisponível: {listagem.status_code}")

    itens = _data(listagem)
    alvo = next((p for p in itens if isinstance(p, dict) and p.get("id")), None)
    if alvo is None:
        pytest.skip("nenhuma permissão para tentar remover")

    resposta = client.delete(f"/api/v1/management/permissions/{alvo['id']}", headers=academia["gerente"])
    assert resposta.status_code == 403, resposta.text


def test_gerente_nao_reescreve_a_matriz_inteira(client: TestClient, academia):
    """Contraprova: esta rota já tinha o gate, e continua tendo."""
    resposta = client.put(
        "/api/v1/management/permissions/matrix",
        headers=academia["gerente"],
        json={"manager": {"members": ["delete"]}},
    )

    assert resposta.status_code == 403, resposta.text


# ── O dono continua podendo ──


def test_dono_cria_permissao(client: TestClient, academia):
    """Contraprova do outro lado: a correção não pode ter travado o dono."""
    resposta = _criar_permissao(client, academia["dono"], "staff", f"rec{uuid.uuid4().hex[:6]}", "read")

    assert resposta.status_code in (200, 201), resposta.text


def test_dono_reescreve_a_matriz(client: TestClient, academia):
    resposta = client.put(
        "/api/v1/management/permissions/matrix",
        headers=academia["dono"],
        json={"staff": {"overview": ["read"]}},
    )

    assert resposta.status_code == 200, resposta.text


def test_papel_invalido_continua_recusado_para_o_dono(client: TestClient, academia):
    """A validação de papel não pode ter sido substituída pelo gate novo."""
    resposta = _criar_permissao(client, academia["dono"], "superadmin", "members", "delete")

    assert resposta.status_code == 422, resposta.text


# ── Isolamento ──


def test_dono_de_outra_academia_nao_mexe_nesta(client: TestClient, academia):
    estranho, estranho_id = _registrar(client, "EscEstranho")
    outra = client.post(
        "/api/v1/management/gyms",
        headers=estranho,
        params={"name": "Outra", "slug": f"outra-{uuid.uuid4().hex[:8]}"},
    )
    assert outra.status_code == 200, outra.text

    resposta = _criar_permissao(
        client,
        {**estranho, "X-Gym-Id": academia["gym_id"]},
        "manager",
        "members",
        "delete",
    )

    assert resposta.status_code in (400, 403, 404), resposta.text
