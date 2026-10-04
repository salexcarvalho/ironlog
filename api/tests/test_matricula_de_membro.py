"""IronLog API — como alguém entra numa academia (`PDR.md` FR-092/093/094).

Não existia caminho. `POST /management/gyms` cria a associação de quem cria a
academia e mais nada no sistema inseria linha em `gym_memberships`: `POST` em
`/management/gyms/{id}/members` respondia 405, porque só havia `GET` e `PATCH`.
Nem convite, nem código de academia, nem cadastro pelo dono.

O efeito é maior do que parece. Sem vínculo, `get_tenant_context` recusa a
requisição inteira: um aluno recém-cadastrado no app white-label da academia,
mandando o `X-Gym-Id` que o próprio app traz embutido, levava 403 em ranking,
preferências sociais e permissões. Toda a superfície multi-tenant só funcionava
para donos.

E deixava um requisito especificado fora de alcance: FR-092 diz que
"profissional pode operar em múltiplas academias". Sem rota de matrícula, o
único vínculo que alguém consegue é o de dono da academia que ele mesmo criou —
dois vínculos exigiam criar duas academias.

A rota reflete a superfície que já existia: mesma permissão do `PATCH`
(`members:write`), mesmo `MemberResponse`, mesma checagem de `gym_id` no
caminho. Ela concede acesso a dado de academia, então grava auditoria (FR-096).

Marcadores `tenant` e `rbac`.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = [pytest.mark.tenant, pytest.mark.rbac]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(resposta):
    corpo = resposta.json()
    return corpo["data"] if isinstance(corpo, dict) and "data" in corpo else corpo


def _registrar(client: TestClient, nome: str) -> tuple[dict[str, str], str, str]:
    email = f"{nome.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": nome, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    corpo = _data(resposta)
    return (
        {"Authorization": f"Bearer {corpo['tokens']['access_token']}"},
        corpo["user"]["id"],
        email,
    )


def _academia(client: TestClient, headers: dict[str, str], nome: str) -> str:
    gym = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": nome, "slug": f"{nome.lower()}-{uuid.uuid4().hex[:8]}"},
    )
    assert gym.status_code == 200, gym.text
    return _data(gym)["id"]


@pytest.fixture(scope="module")
def dono(client: TestClient) -> dict:
    headers, user_id, _ = _registrar(client, "MatriculaDono")
    gym_id = _academia(client, headers, "Academia da Matricula")
    return {"headers": {**headers, "X-Gym-Id": gym_id}, "gym_id": gym_id, "user_id": user_id}


def test_dono_matricula_aluno_por_email(client: TestClient, dono):
    _, aluno_id, aluno_email = _registrar(client, "MatriculaAluno")

    resposta = client.post(
        f"/api/v1/management/gyms/{dono['gym_id']}/members",
        headers=dono["headers"],
        json={"email": aluno_email, "role": "staff"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    criado = _data(resposta)
    assert criado["user_id"] == aluno_id
    assert criado["role"] == "staff"
    assert criado["is_active"] is True

    listados = client.get(
        f"/api/v1/management/gyms/{dono['gym_id']}/members",
        headers=dono["headers"],
        params={"page_size": 50},
    )
    assert aluno_id in {m["user_id"] for m in _data(listados)["members"]}


def test_matriculado_passa_a_enxergar_a_academia(client: TestClient, dono):
    """O 403 que o aluno levava em tudo é o que esta rota resolve."""
    aluno_headers, _, aluno_email = _registrar(client, "MatriculaVisao")
    com_academia = {**aluno_headers, "X-Gym-Id": dono["gym_id"]}

    antes = client.get("/api/v1/social/preferences", headers=com_academia)
    assert antes.status_code == 403, "sem vínculo, a academia tem de estar fechada"

    matricula = client.post(
        f"/api/v1/management/gyms/{dono['gym_id']}/members",
        headers=dono["headers"],
        json={"email": aluno_email},
    )
    assert matricula.status_code in (200, 201), matricula.text

    depois = client.get("/api/v1/social/preferences", headers=com_academia)
    assert depois.status_code == 200, depois.text
    assert _data(depois)["ranking_opt_in"] is False, "entrar na academia não é consentir com o ranking"


def test_profissional_opera_em_duas_academias(client: TestClient):
    """FR-092, que era inalcançável: dois vínculos ativos ao mesmo tempo."""
    prof_headers, _, prof_email = _registrar(client, "MatriculaProf")

    vinculos = []
    for nome in ("Academia Norte", "Academia Sul"):
        dono_headers, _, _ = _registrar(client, f"Dono{nome[9:]}")
        gym_id = _academia(client, dono_headers, nome)
        resposta = client.post(
            f"/api/v1/management/gyms/{gym_id}/members",
            headers={**dono_headers, "X-Gym-Id": gym_id},
            json={"email": prof_email, "role": "professional"},
        )
        assert resposta.status_code in (200, 201), resposta.text
        vinculos.append(gym_id)

    for gym_id in vinculos:
        minhas = client.get(
            "/api/v1/management/permissions/me",
            headers={**prof_headers, "X-Gym-Id": gym_id},
        )
        assert minhas.status_code == 200, minhas.text
        assert _data(minhas)["role"] == "professional"


def test_matricular_duas_vezes_nao_duplica_vinculo(client: TestClient, dono):
    _, aluno_id, aluno_email = _registrar(client, "MatriculaRepetida")
    caminho = f"/api/v1/management/gyms/{dono['gym_id']}/members"

    primeira = client.post(caminho, headers=dono["headers"], json={"email": aluno_email})
    assert primeira.status_code in (200, 201), primeira.text

    segunda = client.post(caminho, headers=dono["headers"], json={"email": aluno_email})
    assert segunda.status_code == 409, f"vínculo duplicado foi aceito: {segunda.text}"

    listados = client.get(caminho, headers=dono["headers"], params={"page_size": 50})
    vinculos = [m for m in _data(listados)["members"] if m["user_id"] == aluno_id]
    assert len(vinculos) == 1, f"o mesmo usuário ficou com {len(vinculos)} vínculos"


def test_quem_saiu_pode_voltar(client: TestClient, dono):
    """Desativar e rematricular é o caminho de quem volta para a academia."""
    _, _, aluno_email = _registrar(client, "MatriculaRetorno")
    caminho = f"/api/v1/management/gyms/{dono['gym_id']}/members"

    entrada = client.post(caminho, headers=dono["headers"], json={"email": aluno_email})
    membership_id = _data(entrada)["id"]

    saida = client.patch(
        f"{caminho}/{membership_id}",
        headers=dono["headers"],
        json={"is_active": False},
    )
    assert saida.status_code == 200, saida.text

    volta = client.post(caminho, headers=dono["headers"], json={"email": aluno_email, "role": "professional"})
    assert volta.status_code in (200, 201), volta.text
    assert _data(volta)["id"] == membership_id, "voltar tem de reaproveitar o vínculo, não criar outro"
    assert _data(volta)["is_active"] is True
    assert _data(volta)["role"] == "professional"


def test_usuario_inexistente_e_papel_invalido_sao_recusados(client: TestClient, dono):
    caminho = f"/api/v1/management/gyms/{dono['gym_id']}/members"

    ninguem = client.post(caminho, headers=dono["headers"], json={"email": "ninguem@example.com"})
    assert ninguem.status_code == 404, ninguem.text

    _, _, email = _registrar(client, "MatriculaPapel")
    papel = client.post(caminho, headers=dono["headers"], json={"email": email, "role": "sindico"})
    assert papel.status_code == 422, papel.text

    vazio = client.post(caminho, headers=dono["headers"], json={})
    assert vazio.status_code == 422, "pedir matrícula sem dizer quem é tem de falhar"


def test_nao_da_para_matricular_na_academia_dos_outros(client: TestClient, dono):
    """O `gym_id` do caminho tem de bater com o da credencial."""
    outro_headers, _, _ = _registrar(client, "MatriculaVizinho")
    outro_gym = _academia(client, outro_headers, "Academia Vizinha")

    _, _, alvo_email = _registrar(client, "MatriculaAlvo")
    invasao = client.post(
        f"/api/v1/management/gyms/{outro_gym}/members",
        headers=dono["headers"],
        json={"email": alvo_email},
    )
    assert invasao.status_code == 403, f"matriculou na academia de outro tenant: {invasao.text}"


def test_a_matricula_fica_registrada_na_auditoria(client: TestClient, dono):
    """Conceder acesso a dado de academia é ação crítica (FR-096)."""
    _, aluno_id, aluno_email = _registrar(client, "MatriculaAuditada")
    resposta = client.post(
        f"/api/v1/management/gyms/{dono['gym_id']}/members",
        headers=dono["headers"],
        json={"email": aluno_email, "role": "staff"},
    )
    assert resposta.status_code in (200, 201), resposta.text

    trilha = client.get(
        "/api/v1/privacy/audit-logs",
        headers=dono["headers"],
        params={"resource_type": "gym_membership", "limit": 200},
    )
    assert trilha.status_code == 200, trilha.text
    registros = [r for r in _data(trilha)["logs"] if r["action"] == "create"]
    assert registros, "matrícula não deixou registro de auditoria"
    assert any(r["resource_id"] == _data(resposta)["id"] for r in registros)
