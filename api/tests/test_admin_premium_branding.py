"""IronLog API — Admin, premium e branding.

Os três estavam entre 32% e 38% de cobertura. Admin controla dado de todos os
usuários, premium decide quem paga e branding é o white-label — a proposta de
valor B2B2C. Nenhum tinha teste do caminho autenticado.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.core.config import settings
from app.main import app

ADMIN_SECRET = "test-admin-secret"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def admin_headers(monkeypatch):
    """Configura o segredo de admin só durante o teste."""
    monkeypatch.setattr(settings, "admin_secret", ADMIN_SECRET)
    return {"Authorization": f"Bearer {ADMIN_SECRET}"}


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _error(response) -> dict:
    body = response.json()
    assert "error" in body, f"resposta sem envelope de erro: {body}"
    return body["error"]


def _register(client: TestClient, prefix: str) -> tuple[dict[str, str], str]:
    email = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"name": prefix, "email": email, "password": "securePassword123!"},
    )
    assert response.status_code in (200, 201), response.text
    payload = _data(response)
    return {"Authorization": f"Bearer {payload['tokens']['access_token']}"}, payload["user"]["id"]


# ── Admin ──


def test_admin_sem_segredo_configurado_responde_503(client: TestClient, monkeypatch):
    """Sem `ADMIN_SECRET` no ambiente, o endpoint não existe na prática.

    Falhar fechado importa: um deploy que esqueceu a variável não pode expor
    a listagem de usuários.
    """
    monkeypatch.setattr(settings, "admin_secret", None)
    client.cookies.clear()
    response = client.get("/api/v1/admin/users")
    assert response.status_code == 503, response.text


def test_admin_sem_header_e_recusado(client: TestClient, admin_headers):
    client.cookies.clear()
    response = client.get("/api/v1/admin/users")
    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_REQUIRED"


def test_admin_com_segredo_errado_e_recusado(client: TestClient, admin_headers):
    response = client.get("/api/v1/admin/users", headers={"Authorization": "Bearer segredo-errado"})
    assert response.status_code in (401, 403)


def test_admin_lista_e_busca_usuarios(client: TestClient, admin_headers):
    _, user_id = _register(client, "AdminTarget")

    listing = client.get("/api/v1/admin/users", headers=admin_headers)
    assert listing.status_code == 200, listing.text
    assert _data(listing)

    detail = client.get(f"/api/v1/admin/users/{user_id}", headers=admin_headers)
    assert detail.status_code == 200, detail.text
    assert _data(detail)["id"] == user_id


def test_admin_busca_usuario_inexistente(client: TestClient, admin_headers):
    response = client.get("/api/v1/admin/users/usr_nao_existe", headers=admin_headers)
    assert response.status_code == 404
    assert _error(response)["code"] == "NOT_FOUND"


def test_admin_remove_usuario(client: TestClient, admin_headers):
    _, user_id = _register(client, "AdminDelete")

    response = client.delete(f"/api/v1/admin/users/{user_id}", headers=admin_headers)
    assert response.status_code == 204, response.text

    depois = client.get(f"/api/v1/admin/users/{user_id}", headers=admin_headers)
    assert depois.status_code == 404


def test_admin_lista_exercicios_e_grupos(client: TestClient, admin_headers):
    exercicios = client.get("/api/v1/admin/exercises", headers=admin_headers)
    assert exercicios.status_code == 200, exercicios.text
    assert _data(exercicios)

    grupos = client.get("/api/v1/admin/muscle-groups", headers=admin_headers)
    assert grupos.status_code == 200, grupos.text
    assert _data(grupos)


def test_admin_cria_e_remove_exercicio(client: TestClient, admin_headers):
    nome = f"Exercício Admin {uuid.uuid4().hex[:6]}"
    created = client.post(
        "/api/v1/admin/exercises",
        headers=admin_headers,
        params={"name": nome, "muscle_group_id": "mg_chest"},
    )
    assert created.status_code == 201, created.text
    exercise_id = _data(created)["id"]

    removed = client.delete(f"/api/v1/admin/exercises/{exercise_id}", headers=admin_headers)
    assert removed.status_code == 204, removed.text


def test_admin_metricas_respondem(client: TestClient, admin_headers):
    response = client.get("/api/v1/admin/metrics", headers=admin_headers)
    assert response.status_code == 200, response.text
    assert _data(response)


# ── Premium ──


def _grant_premium(client: TestClient, user_id: str) -> None:
    expires_at_ms = int((datetime.now(UTC) + timedelta(days=30)).timestamp() * 1000)
    response = client.post(
        "/api/v1/premium/webhook/revenuecat",
        json={
            "event": {
                "type": "INITIAL_PURCHASE",
                "app_user_id": user_id,
                "product_id": "ironlog_premium_monthly",
                "expiration_at_ms": expires_at_ms,
            }
        },
    )
    assert response.status_code == 200, response.text


def test_status_premium_reflete_o_webhook(client: TestClient):
    headers, user_id = _register(client, "PremiumFlow")

    antes = client.get("/api/v1/premium/status", headers=headers)
    assert antes.status_code == 200, antes.text
    assert _data(antes)["is_premium"] is False

    _grant_premium(client, user_id)

    depois = client.get("/api/v1/premium/status", headers=headers)
    assert depois.status_code == 200, depois.text
    assert _data(depois)["is_premium"] is True


def test_analytics_bloqueia_usuario_gratuito_com_codigo_proprio(client: TestClient):
    headers, _ = _register(client, "PremiumGate")

    response = client.get("/api/v1/analytics/summary", headers=headers)
    assert response.status_code == 402, response.text
    assert _error(response)["code"] == "PREMIUM_REQUIRED", (
        "o app precisa distinguir 'pague para ver' de 'sem permissão'"
    )


def test_analytics_libera_apos_assinatura(client: TestClient):
    headers, user_id = _register(client, "PremiumOk")
    _grant_premium(client, user_id)

    response = client.get("/api/v1/analytics/summary", headers=headers)
    assert response.status_code == 200, response.text


def test_webhook_de_expiracao_revoga_o_acesso(client: TestClient):
    headers, user_id = _register(client, "PremiumExpire")
    _grant_premium(client, user_id)

    passado_ms = int((datetime.now(UTC) - timedelta(days=1)).timestamp() * 1000)
    response = client.post(
        "/api/v1/premium/webhook/revenuecat",
        json={
            "event": {
                "type": "EXPIRATION",
                "app_user_id": user_id,
                "product_id": "ironlog_premium_monthly",
                "expiration_at_ms": passado_ms,
            }
        },
    )
    assert response.status_code == 200, response.text

    status_response = client.get("/api/v1/premium/status", headers=headers)
    assert _data(status_response)["is_premium"] is False


def test_webhook_com_corpo_invalido_nao_derruba_a_api(client: TestClient):
    """O RevenueCat reenvia webhooks; um 500 aqui vira retry infinito."""
    response = client.post("/api/v1/premium/webhook/revenuecat", json={"lixo": True})
    assert response.status_code < 500, response.text


# ── Branding / white-label ──


def _create_gym(client: TestClient, prefix: str) -> tuple[dict[str, str], str, str]:
    headers, _ = _register(client, prefix)
    slug = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}"
    response = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": f"Gym {prefix}", "slug": slug},
    )
    assert response.status_code == 200, response.text
    gym_id = _data(response)["id"]
    return {**headers, "X-Gym-Id": gym_id}, gym_id, slug


@pytest.mark.rbac
def test_branding_get_e_patch(client: TestClient):
    headers, _, _ = _create_gym(client, "BrandGet")

    atual = client.get("/api/v1/management/branding", headers=headers)
    assert atual.status_code == 200, atual.text

    patched = client.patch(
        "/api/v1/management/branding",
        headers=headers,
        json={"app_name": "Academia Teste", "primary_color_hex": "#FF6B35"},
    )
    assert patched.status_code == 200, patched.text
    assert _data(patched)["app_name"] == "Academia Teste"


def test_branding_publico_por_slug(client: TestClient):
    headers, _, slug = _create_gym(client, "BrandPublic")
    client.patch(
        "/api/v1/management/branding",
        headers=headers,
        json={"app_name": "Público", "primary_color_hex": "#0C6C76"},
    )

    # O app resolve a marca antes de ter usuário logado — precisa ser anônimo.
    client.cookies.clear()
    response = client.get(f"/api/v1/branding/public/{slug}")
    assert response.status_code == 200, response.text
    assert _data(response)["app_name"] == "Público"


def test_branding_publico_de_slug_inexistente(client: TestClient):
    client.cookies.clear()
    response = client.get("/api/v1/branding/public/academia-que-nao-existe")
    assert response.status_code == 404


@pytest.mark.rbac
def test_branding_exige_tenant(client: TestClient):
    headers, _ = _register(client, "BrandNoTenant")
    response = client.get("/api/v1/management/branding", headers=headers)
    assert response.status_code == 400
    assert _error(response)["code"] == "MISSING_TENANT"


@pytest.mark.rbac
def test_branding_reset_de_assets(client: TestClient):
    headers, _, _ = _create_gym(client, "BrandReset")
    response = client.delete("/api/v1/management/branding/reset-assets", headers=headers)
    assert response.status_code in (200, 204), response.text
