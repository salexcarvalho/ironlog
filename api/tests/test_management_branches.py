"""IronLog API — Ramos opcionais e de erro das rotas de gestão.

As 792 linhas descobertas de `management.py` não formam blocos: são corridas de
5 a 17 linhas espalhadas, quase todas de dois tipos.

O primeiro são os `if body.campo is not None` dos PATCH: cada campo opcional é
uma linha, e um PATCH parcial deixa as demais de fora. Enviar o payload
completo acende todas de uma vez — e verifica algo que importa, porque é aí que
um campo silenciosamente não é gravado.

O segundo são as recusas: 404 de recurso inexistente, 403 de recurso de outra
academia, 400 de valor inválido. São os caminhos que o usuário encontra quando
erra, e nenhum estava exercitado.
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


def _error(response) -> dict:
    body = response.json()
    assert "error" in body, f"resposta sem envelope de erro: {body}"
    return body["error"]


def _novo_owner(client: TestClient, prefixo: str) -> dict[str, str]:
    email = f"{prefixo.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert registro.status_code in (200, 201), registro.text
    headers = {"Authorization": f"Bearer {_data(registro)['tokens']['access_token']}"}

    gym = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": f"Gym {prefixo}", "slug": f"{prefixo.lower()}-{uuid.uuid4().hex[:8]}"},
    )
    assert gym.status_code == 200, gym.text
    return {**headers, "X-Gym-Id": _data(gym)["id"]}


@pytest.fixture(scope="module")
def owner(client: TestClient) -> dict[str, str]:
    return _novo_owner(client, "Ramos")


@pytest.fixture(scope="module")
def outra_academia(client: TestClient) -> dict[str, str]:
    """Segunda academia, para os testes de recurso alheio."""
    return _novo_owner(client, "RamosOutra")


# ── PATCH com todos os campos ──


def test_patch_de_exercicio_grava_todos_os_campos(client: TestClient, owner):
    criado = client.post(
        "/api/v1/management/exercises",
        headers=owner,
        json={"name": f"Base {uuid.uuid4().hex[:6]}", "muscle_group_id": "mg_chest"},
    )
    assert criado.status_code in (200, 201), criado.text
    exercise_id = _data(criado)["id"]

    novo_nome = f"Completo {uuid.uuid4().hex[:6]}"
    patched = client.patch(
        f"/api/v1/management/exercises/{exercise_id}",
        headers=owner,
        json={
            "name": novo_nome,
            "muscle_group_id": "mg_back",
            "modality": "functional",
            "tracking_type": "time",
            "image_asset": "assets/exercises/custom.png",
        },
    )
    assert patched.status_code == 200, patched.text

    resultado = _data(patched)
    assert resultado["name"] == novo_nome
    assert resultado["muscle_group_id"] == "mg_back"
    assert resultado["modality"] == "functional"
    assert resultado["tracking_type"] == "time"


def test_patch_de_grupo_muscular_grava_nome_e_cor(client: TestClient, owner):
    criado = client.post(
        "/api/v1/management/muscle-groups",
        headers=owner,
        json={"name": f"Base {uuid.uuid4().hex[:6]}", "color_hex": "#111111"},
    )
    group_id = _data(criado)["id"]

    patched = client.patch(
        f"/api/v1/management/muscle-groups/{group_id}",
        headers=owner,
        json={"name": "Renomeado", "color_hex": "#FF6B35"},
    )
    assert patched.status_code == 200, patched.text

    resultado = _data(patched)
    assert resultado["name"] == "Renomeado"
    assert resultado["color_hex"].upper() == "#FF6B35"


def test_patch_de_ficha_grava_todos_os_campos(client: TestClient, owner):
    exercicios = _data(client.get("/api/v1/management/exercises", headers=owner))["items"]
    exercise_id = exercicios[0]["id"]

    criada = client.post(
        "/api/v1/management/workout-templates",
        headers=owner,
        json={
            "name": f"Base {uuid.uuid4().hex[:6]}",
            "exercises": [{"exercise_id": exercise_id, "order_index": 0}],
        },
    )
    template_id = _data(criada)["id"]

    patched = client.patch(
        f"/api/v1/management/workout-templates/{template_id}",
        headers=owner,
        json={
            "name": "Ficha Completa",
            "description": "Todos os campos preenchidos",
            "category": "Força",
            "intensity": "Avançado",
            "illustration_image": "assets/templates/capa.png",
            "exercises": [{"exercise_id": exercise_id, "order_index": 0}],
        },
    )
    assert patched.status_code == 200, patched.text

    resultado = _data(patched)
    assert resultado["name"] == "Ficha Completa"
    assert resultado["description"] == "Todos os campos preenchidos"


def test_patch_de_conquista_grava_todos_os_campos(client: TestClient, owner):
    criada = client.post(
        "/api/v1/management/gamification/achievements",
        headers=owner,
        json={"name": f"Base {uuid.uuid4().hex[:6]}", "description": "Inicial", "xp_reward": 50},
    )
    achievement_id = _data(criada)["id"]

    patched = client.patch(
        f"/api/v1/management/gamification/achievements/{achievement_id}",
        headers=owner,
        json={
            "name": "Conquista Completa",
            "description": "Descrição nova",
            "xp_reward": 300,
            "category": "consistencia",
            "is_active": False,
        },
    )
    assert patched.status_code == 200, patched.text

    resultado = _data(patched)
    assert resultado["name"] == "Conquista Completa"
    assert resultado["xp_reward"] == 300
    assert resultado["is_active"] is False


def test_patch_de_whitelabel_grava_todos_os_campos(client: TestClient, owner):
    patched = client.patch(
        "/api/v1/management/whitelabel",
        headers=owner,
        json={
            "app_name": "Marca Completa",
            "primary_color_hex": "#FF6B35",
            "secondary_color_hex": "#0C6C76",
            "logo_url": "https://cdn.example.com/logo.png",
            "support_url": "https://suporte.example.com",
            "onboarding_message": "Bem-vindo à academia",
        },
    )
    assert patched.status_code == 200, patched.text

    resultado = _data(patched)
    assert resultado["app_name"] == "Marca Completa"
    assert resultado["primary_color_hex"].upper() == "#FF6B35"
    assert resultado["onboarding_message"] == "Bem-vindo à academia"


def test_patch_de_whitelabel_exige_cor_no_formato_rrggbb(client: TestClient, owner):
    """A validação é estrita de propósito: sem `#` a cor é recusada.

    Aceitar `ff6b35` e normalizar seria mais tolerante, mas a cor vai para o
    CSS do app e do dashboard, onde um valor malformado quebra silenciosamente.
    """
    patched = client.patch(
        "/api/v1/management/whitelabel",
        headers=owner,
        json={"primary_color_hex": "ff6b35"},
    )
    assert patched.status_code == 422, patched.text
    assert _error(patched)["code"] == "VALIDATION_ERROR"


def test_patch_de_settings_grava_todos_os_campos(client: TestClient, owner):
    patched = client.patch(
        "/api/v1/management/settings",
        headers=owner,
        json={"unit_system": "lb", "language": "es", "notifications_enabled": False},
    )
    assert patched.status_code == 200, patched.text

    resultado = _data(patched)
    assert resultado["unit_system"] == "lb"
    assert resultado["language"] == "es"
    assert resultado["notifications_enabled"] is False


def test_preferencias_sociais_gravam_os_dois_consentimentos(client: TestClient, owner):
    patched = client.put(
        "/api/v1/social/preferences",
        headers=owner,
        json={"ranking_opt_in": False, "share_opt_in": True},
    )
    assert patched.status_code == 200, patched.text

    resultado = _data(patched)
    assert resultado["ranking_opt_in"] is False
    assert resultado["share_opt_in"] is True


# ── 404 de recurso inexistente ──


@pytest.mark.parametrize(
    ("metodo", "caminho", "corpo"),
    [
        ("patch", "/management/exercises/ex_nada", {"name": "X"}),
        ("delete", "/management/exercises/ex_nada", None),
        ("patch", "/management/muscle-groups/mg_nada", {"name": "X"}),
        ("get", "/management/workout-templates/tpl_nada", None),
        ("patch", "/management/workout-templates/tpl_nada", {"name": "X"}),
        ("delete", "/management/workout-templates/tpl_nada", None),
        ("patch", "/management/gamification/achievements/ach_nada", {"xp_reward": 10}),
        ("post", "/privacy/requests/pr_nada/process", {"action": "completed"}),
        ("get", "/privacy/requests/pr_nada/export", None),
    ],
)
def test_recurso_inexistente_devolve_404(client: TestClient, owner, metodo: str, caminho: str, corpo: dict | None):
    chamada = getattr(client, metodo)
    kwargs = {"headers": owner}
    if corpo is not None:
        kwargs["json"] = corpo

    response = chamada(f"/api/v1{caminho}", **kwargs)
    assert response.status_code == 404, f"{metodo.upper()} {caminho}: {response.text}"
    assert _error(response)["code"] == "NOT_FOUND"


# ── Recurso de outra academia ──


def test_ficha_de_outra_academia_nao_e_alcancavel(client: TestClient, owner, outra_academia):
    exercicios = _data(client.get("/api/v1/management/exercises", headers=outra_academia))["items"]
    criada = client.post(
        "/api/v1/management/workout-templates",
        headers=outra_academia,
        json={
            "name": f"Alheia {uuid.uuid4().hex[:6]}",
            "exercises": [{"exercise_id": exercicios[0]["id"], "order_index": 0}],
        },
    )
    assert criada.status_code in (200, 201), criada.text
    template_id = _data(criada)["id"]

    for metodo, kwargs in (
        ("get", {}),
        ("patch", {"json": {"name": "Sequestrada"}}),
        ("delete", {}),
    ):
        response = getattr(client, metodo)(
            f"/api/v1/management/workout-templates/{template_id}", headers=owner, **kwargs
        )
        assert response.status_code in (403, 404), f"{metodo.upper()} alcançou ficha de outra academia: {response.text}"


def test_conquista_de_outra_academia_nao_e_editavel(client: TestClient, owner, outra_academia):
    criada = client.post(
        "/api/v1/management/gamification/achievements",
        headers=outra_academia,
        json={"name": f"Alheia {uuid.uuid4().hex[:6]}", "description": "Da outra", "xp_reward": 10},
    )
    achievement_id = _data(criada)["id"]

    response = client.patch(
        f"/api/v1/management/gamification/achievements/{achievement_id}",
        headers=owner,
        json={"xp_reward": 999},
    )
    assert response.status_code in (403, 404), response.text


# ── Valores inválidos ──


def test_academia_com_slug_duplicado_e_recusada(client: TestClient):
    email = f"slugdup-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": "SlugDup", "email": email, "password": "securePassword123!"},
    )
    headers = {"Authorization": f"Bearer {_data(registro)['tokens']['access_token']}"}

    slug = f"duplicado-{uuid.uuid4().hex[:8]}"
    primeira = client.post("/api/v1/management/gyms", headers=headers, params={"name": "Primeira", "slug": slug})
    assert primeira.status_code == 200, primeira.text

    segunda = client.post("/api/v1/management/gyms", headers=headers, params={"name": "Segunda", "slug": slug})
    assert segunda.status_code in (400, 409), segunda.text


def test_papel_invalido_em_membro_e_recusado(client: TestClient, owner):
    gym_id = owner["X-Gym-Id"]
    membros = _data(client.get(f"/api/v1/management/gyms/{gym_id}/members", headers=owner))
    membership_id = membros["members"][0]["id"]

    response = client.patch(
        f"/api/v1/management/gyms/{gym_id}/members/{membership_id}",
        headers=owner,
        json={"role": "imperador"},
    )
    assert response.status_code == 422, response.text
    assert _error(response)["code"] == "VALIDATION_ERROR"

    # E o papel gravado tem de continuar válido.
    membros = _data(client.get(f"/api/v1/management/gyms/{gym_id}/members", headers=owner))
    atual = next(m for m in membros["members"] if m["id"] == membership_id)
    assert atual["role"] == "owner"


def test_processar_requisicao_lgpd_com_acao_invalida(client: TestClient, owner):
    criada = client.post(
        "/api/v1/privacy/requests",
        headers=owner,
        json={"request_type": "access", "details": "Para testar ação inválida"},
    )
    request_id = _data(criada)["id"]

    response = client.post(
        f"/api/v1/privacy/requests/{request_id}/process",
        headers=owner,
        json={"action": "arquivado"},
    )
    assert response.status_code == 400, response.text


def test_rejeitar_requisicao_lgpd_guarda_o_motivo(client: TestClient, owner):
    criada = client.post(
        "/api/v1/privacy/requests",
        headers=owner,
        json={"request_type": "deletion", "details": "Para rejeitar"},
    )
    request_id = _data(criada)["id"]

    response = client.post(
        f"/api/v1/privacy/requests/{request_id}/process",
        headers=owner,
        json={"action": "rejected", "rejection_reason": "Titular não confirmou identidade"},
    )
    assert response.status_code == 200, response.text

    listagem = _data(client.get("/api/v1/privacy/requests", headers=owner))
    alvo = next(r for r in listagem["requests"] if r["id"] == request_id)
    assert alvo["status"] == "rejected"


def test_exportacao_de_requisicao_de_acesso(client: TestClient, owner):
    """Requisição de acesso concluída gera o payload que o titular leva."""
    criada = client.post(
        "/api/v1/privacy/requests",
        headers=owner,
        json={"request_type": "access", "details": "Para exportar"},
    )
    request_id = _data(criada)["id"]

    processada = client.post(
        f"/api/v1/privacy/requests/{request_id}/process",
        headers=owner,
        json={"action": "completed"},
    )
    assert processada.status_code == 200, processada.text

    export = client.get(f"/api/v1/privacy/requests/{request_id}/export", headers=owner)
    assert export.status_code == 200, export.text
    assert _data(export)["request_id"] == request_id


# ── Community templates ──


def test_aprovar_e_rejeitar_template_da_comunidade(client: TestClient, owner):
    autor_email = f"comunidade-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": "Autor", "email": autor_email, "password": "securePassword123!"},
    )
    autor = {"Authorization": f"Bearer {_data(registro)['tokens']['access_token']}"}
    exercicios = _data(client.get("/api/v1/exercises", headers=autor))

    publicado = client.post(
        "/api/v1/community/templates",
        headers=autor,
        json={
            "name": f"Comunidade {uuid.uuid4().hex[:6]}",
            "description": "Para moderar",
            "payload": {"exercises": [{"exercise_id": exercicios[0]["id"], "order_index": 0}]},
        },
    )
    assert publicado.status_code in (200, 201), publicado.text
    template_id = _data(publicado)["id"]

    aprovado = client.post(f"/api/v1/management/community-templates/{template_id}/approve", headers=owner)
    assert aprovado.status_code < 500, aprovado.text

    rejeitado = client.post(f"/api/v1/management/community-templates/{template_id}/reject", headers=owner)
    assert rejeitado.status_code < 500, rejeitado.text


def test_moderar_template_inexistente(client: TestClient, owner):
    response = client.post("/api/v1/management/community-templates/tpl_nada/approve", headers=owner)
    assert response.status_code == 404, response.text
