"""IronLog API — Grupo muscular vazava entre academias.

`muscle_groups` não tinha coluna de academia. A rota de listagem se descrevia
como "global + gym-custom" na própria docstring, mas não havia o que
distinguisse um do outro: todo grupo era global de fato.

Reproduzido antes da correção:

- academia A cria "SEGREDO DA ACADEMIA A" → aparece na listagem da academia B;
- academia B faz `PATCH` nesse grupo → 200, e A passa a ver o nome novo;
- academia B renomeia "Peito", grupo do catálogo de seed → 200, para a
  plataforma inteira, nome e cor;
- `exercise_count` contava exercício de toda a plataforma, então A lia pela
  contagem quantos exercícios B tinha em cada grupo.

`SPECS.md` §4.7 trata isolamento por academia como bloqueador de release.

`gym_id` nulo ficou reservado ao catálogo global — visível a todos, somente
leitura pela API.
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


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _registrar_sem_academia(client: TestClient, prefixo: str) -> tuple[dict[str, str], str]:
    """Usuário autenticado sem vínculo com academia nenhuma."""
    email = f"{prefixo.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert registro.status_code in (200, 201), registro.text
    dados = _data(registro)
    return {"Authorization": f"Bearer {dados['tokens']['access_token']}"}, dados["user"]["id"]


def _academia(client: TestClient, nome: str) -> dict[str, str]:
    email = f"{nome.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": nome, "email": email, "password": "securePassword123!"},
    )
    assert registro.status_code in (200, 201), registro.text
    headers = {"Authorization": f"Bearer {_data(registro)['tokens']['access_token']}"}

    academia = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": nome, "slug": f"{nome.lower()}-{uuid.uuid4().hex[:8]}"},
    )
    assert academia.status_code == 200, academia.text
    return {**headers, "X-Gym-Id": _data(academia)["id"]}


@pytest.fixture(scope="module")
def academia_a(client: TestClient) -> dict[str, str]:
    return _academia(client, "AcademiaA")


@pytest.fixture(scope="module")
def academia_b(client: TestClient) -> dict[str, str]:
    return _academia(client, "AcademiaB")


def _grupos(client: TestClient, headers: dict[str, str]) -> list[dict]:
    resposta = client.get("/api/v1/management/muscle-groups", headers=headers)
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


def _criar_grupo(client: TestClient, headers: dict[str, str], nome: str) -> str:
    resposta = client.post(
        "/api/v1/management/muscle-groups",
        headers=headers,
        json={"name": nome, "color_hex": "#FF0000"},
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["id"]


# ── Vazamento na listagem ──


def test_grupo_de_uma_academia_nao_aparece_na_outra(client: TestClient, academia_a, academia_b):
    nome = f"Segredo A {uuid.uuid4().hex[:6]}"
    grupo_id = _criar_grupo(client, academia_a, nome)

    assert any(g["id"] == grupo_id for g in _grupos(client, academia_a)), "a dona precisa ver o próprio grupo"
    assert not any(g["id"] == grupo_id for g in _grupos(client, academia_b)), (
        "grupo da academia A apareceu na listagem da academia B"
    )


def test_catalogo_global_continua_visivel_para_todos(client: TestClient, academia_a, academia_b):
    """Os grupos de seed são o catálogo comum — separar não pode escondê-los."""
    globais_a = {g["id"] for g in _grupos(client, academia_a) if g["id"].startswith("mg_") and "custom" not in g["id"]}
    globais_b = {g["id"] for g in _grupos(client, academia_b) if g["id"].startswith("mg_") and "custom" not in g["id"]}
    assert globais_a
    assert globais_a == globais_b


# ── Escrita cruzada ──


def test_academia_nao_renomeia_grupo_de_outra(client: TestClient, academia_a, academia_b):
    nome = f"Nao mexa {uuid.uuid4().hex[:6]}"
    grupo_id = _criar_grupo(client, academia_a, nome)

    invasao = client.patch(
        f"/api/v1/management/muscle-groups/{grupo_id}",
        headers=academia_b,
        json={"name": "RENOMEADO PELA B", "color_hex": "#00FF00"},
    )
    assert invasao.status_code == 404, invasao.text

    atual = next(g for g in _grupos(client, academia_a) if g["id"] == grupo_id)
    assert atual["name"] == nome
    assert atual["color_hex"] == "#FF0000"


def test_grupo_global_do_catalogo_e_somente_leitura(client: TestClient, academia_a, academia_b):
    """Era o pior caso: renomear "Peito" mudava o nome para toda a plataforma."""
    global_id = next(g["id"] for g in _grupos(client, academia_a) if "custom" not in g["id"])
    nome_antes = next(g["name"] for g in _grupos(client, academia_a) if g["id"] == global_id)

    invasao = client.patch(
        f"/api/v1/management/muscle-groups/{global_id}",
        headers=academia_b,
        json={"name": "SEQUESTRADO"},
    )
    assert invasao.status_code == 404, invasao.text
    assert next(g["name"] for g in _grupos(client, academia_a) if g["id"] == global_id) == nome_antes


def test_a_dona_renomeia_o_proprio_grupo(client: TestClient, academia_a):
    """Contraprova do 404 acima: a academia dona continua podendo editar."""
    grupo_id = _criar_grupo(client, academia_a, f"Meu grupo {uuid.uuid4().hex[:6]}")

    resposta = client.patch(
        f"/api/v1/management/muscle-groups/{grupo_id}",
        headers=academia_a,
        json={"name": "Renomeado pela dona", "color_hex": "#123456"},
    )
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["name"] == "Renomeado pela dona"
    assert _data(resposta)["color_hex"] == "#123456"


def test_grupo_inexistente_tambem_da_404(client: TestClient, academia_a):
    resposta = client.patch(
        "/api/v1/management/muscle-groups/mg_custom_naoexiste",
        headers=academia_a,
        json={"name": "X"},
    )
    assert resposta.status_code == 404


# ── Contagem ──


def test_contagem_de_exercicios_nao_conta_os_da_outra_academia(client: TestClient, academia_a, academia_b):
    """`exercise_count` era global: uma academia lia o volume da outra."""
    grupo_a = _criar_grupo(client, academia_a, f"Contagem {uuid.uuid4().hex[:6]}")

    criado = client.post(
        "/api/v1/management/exercises",
        headers=academia_a,
        json={"name": f"Exercicio A {uuid.uuid4().hex[:6]}", "muscle_group_id": grupo_a},
    )
    assert criado.status_code in (200, 201), criado.text

    contagem_a = next(g["exercise_count"] for g in _grupos(client, academia_a) if g["id"] == grupo_a)
    assert contagem_a == 1

    # A academia B nem enxerga o grupo — e portanto nunca a contagem dele.
    assert not any(g["id"] == grupo_a for g in _grupos(client, academia_b))


# ── A mesma decisão nas outras superfícies ──
#
# `muscle_groups` ganhou `gym_id` e três rotas liam a tabela. Só a de gestão foi
# corrigida junto; as outras duas continuaram devolvendo tudo:
#
# | Rota                                | superfície   | filtrava |
# |-------------------------------------|--------------|----------|
# | `GET /management/muscle-groups`     | dashboard    | sim      |
# | `GET /exercises/muscle-groups`      | app          | **não**  |
# | `ironlog_list_muscle_groups` (MCP)  | agente       | **não**  |
#
# A rota irmã no mesmo arquivo do app, `GET /exercises/`, filtra `is_default` —
# a superfície é o catálogo global. Esta não filtrava nada.


def test_catalogo_do_app_nao_devolve_grupo_de_academia(client: TestClient, academia_a):
    """Reproduzido: usuário sem vínculo nenhum via o grupo privado da academia."""
    nome = f"Privado do app {uuid.uuid4().hex[:6]}"
    _criar_grupo(client, academia_a, nome)

    estranho, _ = _registrar_sem_academia(client, "SemVinculo")
    resposta = client.get("/api/v1/exercises/muscle-groups", headers=estranho)
    assert resposta.status_code == 200, resposta.text
    assert not any(g["name"] == nome for g in _data(resposta)), (
        "grupo de academia apareceu no catálogo do app para quem não é membro"
    )


def test_catalogo_do_app_continua_servindo_o_global(client: TestClient):
    """Contraprova: o catálogo de seed é o que essa rota existe para servir."""
    estranho, _ = _registrar_sem_academia(client, "SemVinculo2")
    resposta = client.get("/api/v1/exercises/muscle-groups", headers=estranho)
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta), "o catálogo global sumiu junto"


def test_a_rota_irma_do_app_ja_filtrava(client: TestClient, academia_a):
    """`GET /exercises/` filtra `is_default` — era a decisão que faltava copiar."""
    nome = f"Exercicio privado {uuid.uuid4().hex[:6]}"
    criado = client.post("/api/v1/management/exercises", headers=academia_a, json={"name": nome})
    assert criado.status_code in (200, 201), criado.text

    estranho, _ = _registrar_sem_academia(client, "SemVinculo3")
    resposta = client.get("/api/v1/exercises/", headers=estranho)
    assert resposta.status_code == 200, resposta.text
    assert not any(e["name"] == nome for e in _data(resposta))
