"""IronLog API — Varredura de todas as leituras de gestão.

`management.py` tem 1467 statements e 54 rotas num arquivo só, com boa parte
sem cobertura. Testar cada endpoint em profundidade é caro; garantir que
nenhum deles responde 500 é barato e pega exatamente a classe de defeito que
derrubou o branding — `await` esquecido numa sessão assíncrona, que só aparece
quando a linha executa.

Cada endpoint é exercido como `owner` de uma academia real, que é o caminho que
o dashboard usa.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

# Toda leitura de gestão declarada sem parâmetro de rota. Manter em sincronia
# com `management.py`: um endpoint novo que não entra aqui não é varrido.
READ_ENDPOINTS = [
    "/management/community-templates",
    "/management/consultations/slots",
    "/management/consultations/stats",
    "/management/exercises",
    "/management/gamification/achievements",
    "/management/gamification/levels",
    "/management/gamification/overview",
    "/management/gamification/xp-rules",
    "/management/gyms",
    "/management/metrics/global",
    "/management/metrics/ops",
    "/management/muscle-groups",
    "/management/overview",
    "/management/permissions",
    "/management/permissions/matrix",
    "/management/permissions/me",
    "/management/premium/stats",
    "/management/referrals/stats",
    "/management/settings",
    "/management/whitelabel",
    "/management/workout-templates",
    "/privacy/audit-logs",
    "/privacy/requests",
    "/social/leaderboard",
    "/social/moderation/reports",
    "/social/preferences",
]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


@pytest.fixture(scope="module")
def owner(client: TestClient) -> dict[str, str]:
    """Headers de um owner com academia própria — o contexto do dashboard."""
    prefix = "MgmtSmoke"
    email = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    registered = client.post(
        "/api/v1/auth/register",
        json={"name": prefix, "email": email, "password": "securePassword123!"},
    )
    assert registered.status_code in (200, 201), registered.text
    headers = {"Authorization": f"Bearer {_data(registered)['tokens']['access_token']}"}

    gym = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Gym Smoke", "slug": f"smoke-{uuid.uuid4().hex[:8]}"},
    )
    assert gym.status_code == 200, gym.text
    return {**headers, "X-Gym-Id": _data(gym)["id"]}


@pytest.mark.rbac
@pytest.mark.parametrize("path", READ_ENDPOINTS)
def test_leitura_de_gestao_nao_estoura(client: TestClient, owner, path: str):
    """Nenhuma leitura de gestão pode responder 5xx para um owner legítimo."""
    response = client.get(f"/api/v1{path}", headers=owner)
    assert response.status_code < 500, f"{path} respondeu {response.status_code}: {response.text}"
    assert response.status_code != 404, f"{path} não está registrada"


@pytest.mark.rbac
@pytest.mark.parametrize("path", READ_ENDPOINTS)
def test_leitura_de_gestao_exige_autenticacao(client: TestClient, path: str):
    """Nenhuma leitura de gestão pode responder para quem não está logado."""
    client.cookies.clear()
    response = client.get(f"/api/v1{path}")
    assert response.status_code in (400, 401, 403), f"{path} respondeu {response.status_code} sem autenticação"


@pytest.mark.tenant
@pytest.mark.parametrize("path", READ_ENDPOINTS)
def test_leitura_de_gestao_recusa_academia_alheia(client: TestClient, path: str):
    """Autenticado, mas apontando para uma academia da qual não é membro.

    Cobre o bloqueador de isolamento de tenant (SPECS.md §4.7) em toda a
    superfície de leitura, não só no `/overview`.
    """
    email = f"intruso-{uuid.uuid4().hex[:8]}@example.com"
    registered = client.post(
        "/api/v1/auth/register",
        json={"name": "Intruso", "email": email, "password": "securePassword123!"},
    )
    assert registered.status_code in (200, 201), registered.text
    headers = {
        "Authorization": f"Bearer {_data(registered)['tokens']['access_token']}",
        "X-Gym-Id": "gym_que_nao_existe",
    }

    response = client.get(f"/api/v1{path}", headers=headers)

    # `/management/gyms` e `/privacy/requests` são do próprio usuário e não
    # dependem de tenant; as demais têm de barrar.
    if path in ("/management/gyms", "/privacy/requests"):
        assert response.status_code < 500, response.text
        return

    assert response.status_code == 403, f"{path} respondeu {response.status_code} para academia alheia: {response.text}"
    assert response.json()["error"]["code"] == "TENANT_ACCESS_DENIED"


@pytest.mark.rbac
def test_geracao_de_snapshot_de_ranking(client: TestClient, owner):
    """O gerador de snapshots carregava os mesmos dois defeitos do ranking.

    É um POST, então a varredura de leituras acima não o alcançava — e as duas
    cópias da mesma consulta divergiram sem ninguém notar.
    """
    response = client.post(
        "/api/v1/management/social/leaderboard/snapshots/generate",
        headers=owner,
        params={"period": "weekly"},
    )
    assert response.status_code < 500, response.text
