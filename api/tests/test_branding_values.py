"""IronLog API — Cor e URL de marca nas três rotas que escrevem a mesma tabela.

`GymBrandingModel` tem três caminhos de escrita e um deles não validava as URLs:

| Rota                           | quem pode               | validava a URL |
|--------------------------------|-------------------------|----------------|
| `PATCH /management/whitelabel` | `branding:write` (RBAC) | sim            |
| `POST /whitelabel/config/me`   | qualquer autenticado    | **não**        |
| `POST /management/branding/*`  | `branding:write` (RBAC) | não recebe URL |

A do meio fazia `.strip()` e mais nada. O app Flutter checa o esquema na tela,
mas validação de cliente não é validação.

Reproduzido antes da correção: `support_url` com `javascript:alert(...)` e
`logo_url` com `data:text/html;base64,...` entravam no banco e saíam por
`GET /whitelabel/config/{gym_slug}` — que é **público, sem autenticação**, e é
justamente o endpoint que o app usa para carregar a marca pelo slug.
`support_url` vira `href` de link na interface.

O regex de cor estava declarado três vezes, em três routers; um deles nem usava.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.core.branding_values import normalize_hex_color, normalize_http_url
from app.main import app

pytestmark = pytest.mark.contract

ESQUEMAS_PERIGOSOS = [
    "javascript:alert(document.cookie)",
    "JavaScript:alert(1)",
    "data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==",
    "vbscript:msgbox(1)",
    "file:///etc/passwd",
    "ftp://exemplo.com/arquivo",
    "//exemplo.com/sem-esquema",
]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


@pytest.fixture(scope="module")
def dono(client: TestClient) -> dict:
    email = f"marca-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": "Dono", "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    dados = _data(resposta)
    return {"Authorization": f"Bearer {dados['tokens']['access_token']}"}


def _payload(slug: str, **overrides) -> dict:
    base = {
        "gym_name": "Academia da Marca",
        "gym_slug": slug,
        "app_name": "App da Marca",
        "primary_color_hex": "#FF6B35",
        "secondary_color_hex": "#0B1220",
    }
    base.update(overrides)
    return base


# ── A função compartilhada ──


@pytest.mark.parametrize("url", ESQUEMAS_PERIGOSOS)
def test_url_fora_de_http_https_e_recusada(url: str):
    with pytest.raises(Exception) as exc:
        normalize_http_url(url, field_name="support_url")
    assert getattr(exc.value, "status_code", None) == 422


@pytest.mark.parametrize("url", ["http://exemplo.com", "https://exemplo.com/suporte?a=1", "HTTPS://EXEMPLO.COM"])
def test_url_http_e_https_passam(url: str):
    assert normalize_http_url(url, field_name="support_url") == url.strip()


@pytest.mark.parametrize("vazio", [None, "", "   "])
def test_url_vazia_vira_nulo(vazio):
    assert normalize_http_url(vazio, field_name="support_url") is None


def test_url_sem_host_e_recusada():
    with pytest.raises(Exception) as exc:
        normalize_http_url("http://", field_name="logo_url")
    assert getattr(exc.value, "status_code", None) == 422


def test_cor_e_normalizada_para_maiuscula():
    assert normalize_hex_color("  #ff6b35  ", field_name="primary_color_hex") == "#FF6B35"


@pytest.mark.parametrize("cor", ["#GGG", "FF6B35", "#FF6B3", "#FF6B355", "rgb(1,2,3)"])
def test_cor_invalida_e_recusada(cor: str):
    with pytest.raises(Exception) as exc:
        normalize_hex_color(cor, field_name="primary_color_hex")
    assert getattr(exc.value, "status_code", None) == 422


def test_a_regra_e_uma_so_nos_tres_routers():
    """Contraprova: não há mais três cópias do mesmo regex."""
    from app.routers import branding, management, whitelabel

    for modulo in (branding, management, whitelabel):
        assert not hasattr(modulo, "HEX_COLOR_REGEX"), modulo.__name__
        assert not hasattr(modulo, "_HEX_COLOR_REGEX"), modulo.__name__
        assert not hasattr(modulo, "_validate_hex"), modulo.__name__
    assert management.normalize_http_url is normalize_http_url
    assert whitelabel.normalize_http_url is normalize_http_url


# ── A rota que não validava ──


@pytest.mark.parametrize("url", ESQUEMAS_PERIGOSOS)
def test_upsert_recusa_support_url_perigosa(client: TestClient, dono, url: str):
    resposta = client.post(
        "/api/v1/whitelabel/config/me",
        headers=dono,
        json=_payload(f"wl-{uuid.uuid4().hex[:8]}", support_url=url),
    )
    assert resposta.status_code == 422, resposta.text


@pytest.mark.parametrize("url", ESQUEMAS_PERIGOSOS[:3])
def test_upsert_recusa_logo_url_perigosa(client: TestClient, dono, url: str):
    resposta = client.post(
        "/api/v1/whitelabel/config/me",
        headers=dono,
        json=_payload(f"wl-{uuid.uuid4().hex[:8]}", logo_url=url),
    )
    assert resposta.status_code == 422, resposta.text


def test_upsert_aceita_url_http(client: TestClient, dono):
    slug = f"wl-{uuid.uuid4().hex[:8]}"
    resposta = client.post(
        "/api/v1/whitelabel/config/me",
        headers=dono,
        json=_payload(slug, support_url="https://suporte.exemplo.com", logo_url="https://cdn.exemplo.com/logo.png"),
    )
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["support_url"] == "https://suporte.exemplo.com"


def test_o_endpoint_publico_nao_serve_esquema_perigoso(client: TestClient, dono):
    """É por aqui que a marca sai: público, sem autenticação, buscado pelo slug."""
    slug = f"wl-{uuid.uuid4().hex[:8]}"
    client.post(
        "/api/v1/whitelabel/config/me",
        headers=dono,
        json=_payload(slug, support_url="https://suporte.exemplo.com"),
    )
    recusada = client.post(
        "/api/v1/whitelabel/config/me",
        headers=dono,
        json=_payload(slug, support_url="javascript:alert(1)"),
    )
    assert recusada.status_code == 422

    publica = client.get(f"/api/v1/whitelabel/config/{slug}")
    assert publica.status_code == 200, publica.text
    assert _data(publica)["support_url"] == "https://suporte.exemplo.com"
