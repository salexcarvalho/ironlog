"""IronLog API — Uploads de marca do white-label.

`branding.py` tinha 187 linhas sem cobertura, quase todas nos endpoints de
upload. Os dois bugs de 500 já encontrados neste arquivo apareceram testando só
o PATCH; os uploads em si — validação de tipo e tamanho, geração de variantes,
gravação da URL — nunca foram exercitados.

O serviço de storage segue mockado pelo `conftest` (subir a app não exige um
MinIO de pé); o que se testa aqui é a lógica do endpoint em volta dele.
"""

from __future__ import annotations

import io
import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")
pytest.importorskip("PIL")

from PIL import Image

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


def _png(size: tuple[int, int] = (512, 512)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, "#FF6B35").save(buffer, "PNG")
    return buffer.getvalue()


@pytest.fixture(scope="module")
def academia(client: TestClient) -> dict:
    email = f"brandup-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": "BrandUp", "email": email, "password": "securePassword123!"},
    )
    assert registro.status_code in (200, 201), registro.text
    headers = {"Authorization": f"Bearer {_data(registro)['tokens']['access_token']}"}

    slug = f"brandup-{uuid.uuid4().hex[:8]}"
    gym = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Academia Marca", "slug": slug},
    )
    assert gym.status_code == 200, gym.text
    return {"owner": {**headers, "X-Gym-Id": _data(gym)["id"]}, "slug": slug}


# ── Logo do dashboard ──


def test_upload_de_logo_do_dashboard(client: TestClient, academia):
    response = client.post(
        "/api/v1/management/branding/dashboard-logo",
        headers=academia["owner"],
        files={"logo": ("logo.png", _png((400, 120)), "image/png")},
        data={"variant": "1x"},
    )
    assert response.status_code in (200, 201), response.text

    atual = client.get("/api/v1/management/branding", headers=academia["owner"])
    assert _data(atual)["dashboard_logo_url"], "a URL do logo tem de ficar gravada"


def test_upload_aceita_a_variante_retina(client: TestClient, academia):
    response = client.post(
        "/api/v1/management/branding/dashboard-logo",
        headers=academia["owner"],
        files={"logo": ("logo@2x.png", _png((800, 240)), "image/png")},
        data={"variant": "2x"},
    )
    assert response.status_code in (200, 201), response.text

    atual = _data(client.get("/api/v1/management/branding", headers=academia["owner"]))
    assert atual["dashboard_logo_2x_url"]


def test_upload_recusa_tipo_nao_permitido(client: TestClient, academia):
    response = client.post(
        "/api/v1/management/branding/dashboard-logo",
        headers=academia["owner"],
        files={"logo": ("planilha.csv", b"a,b,c\n1,2,3", "text/csv")},
        data={"variant": "1x"},
    )
    assert response.status_code == 400, response.text
    assert _error(response)["code"] == "INVALID_REQUEST"


def test_upload_aceita_png_com_content_type_errado(client: TestClient, academia):
    """Navegador e cliente HTTP às vezes mandam `application/octet-stream`.

    A validação cai para a extensão nesse caso — recusar um PNG legítimo por
    causa do cabeçalho seria hostil.
    """
    response = client.post(
        "/api/v1/management/branding/dashboard-logo",
        headers=academia["owner"],
        files={"logo": ("logo.png", _png((400, 120)), "application/octet-stream")},
        data={"variant": "1x"},
    )
    assert response.status_code in (200, 201), response.text


def test_upload_recusa_arquivo_grande_demais(client: TestClient, academia):
    # 6 MB de ruído: acima do limite de 5 MB dos logos.
    grande = b"\x89PNG\r\n\x1a\n" + b"\x00" * (6 * 1024 * 1024)
    response = client.post(
        "/api/v1/management/branding/dashboard-logo",
        headers=academia["owner"],
        files={"logo": ("gigante.png", grande, "image/png")},
        data={"variant": "1x"},
    )
    assert response.status_code == 413, response.text


# ── Logo e ícones do app ──


def test_upload_de_logo_do_app(client: TestClient, academia):
    response = client.post(
        "/api/v1/management/branding/app-logo",
        headers=academia["owner"],
        files={"logo": ("app-logo.png", _png((512, 512)), "image/png")},
    )
    assert response.status_code in (200, 201), response.text

    atual = _data(client.get("/api/v1/management/branding", headers=academia["owner"]))
    assert atual["app_logo_url"]


def test_upload_do_conjunto_de_icones(client: TestClient, academia):
    """O ícone 1024 gera 192 e 512 automaticamente (`upload_and_resize`)."""
    response = client.post(
        "/api/v1/management/branding/app-icons",
        headers=academia["owner"],
        files={"icon_1024": ("icon.png", _png((1024, 1024)), "image/png")},
    )
    assert response.status_code in (200, 201), response.text

    atual = _data(client.get("/api/v1/management/branding", headers=academia["owner"]))
    assert atual["app_icon_1024_url"]


def test_upload_de_icones_adaptativos(client: TestClient, academia):
    response = client.post(
        "/api/v1/management/branding/app-icons",
        headers=academia["owner"],
        files={
            "adaptive_bg": ("bg.png", _png((432, 432)), "image/png"),
            "adaptive_fg": ("fg.png", _png((432, 432)), "image/png"),
        },
    )
    assert response.status_code in (200, 201), response.text


def test_upload_de_icones_sem_nenhum_arquivo(client: TestClient, academia):
    """Chamar sem enviar nada não pode estourar — no máximo recusar."""
    response = client.post("/api/v1/management/branding/app-icons", headers=academia["owner"])
    assert response.status_code < 500, response.text


# ── Favicon ──


def test_upload_de_favicon(client: TestClient, academia):
    response = client.post(
        "/api/v1/management/branding/favicon",
        headers=academia["owner"],
        files={"favicon": ("favicon.png", _png((32, 32)), "image/png")},
    )
    assert response.status_code in (200, 201), response.text

    atual = _data(client.get("/api/v1/management/branding", headers=academia["owner"]))
    assert atual["favicon_url"]


# ── Versionamento e reset ──


def test_versao_da_marca_avanca_a_cada_mudanca(client: TestClient, academia):
    """O app usa `brand_version` para saber quando recarregar os assets."""
    antes = _data(client.get("/api/v1/management/branding", headers=academia["owner"]))

    patch = client.patch(
        "/api/v1/management/branding",
        headers=academia["owner"],
        json={"app_name": f"Marca {uuid.uuid4().hex[:6]}"},
    )
    assert patch.status_code == 200, patch.text

    depois = _data(patch)
    assert depois["brand_version"] != antes.get("brand_version"), (
        "sem trocar a versão, o app continua servindo o asset antigo do cache"
    )


def test_reset_de_um_asset_especifico(client: TestClient, academia):
    client.post(
        "/api/v1/management/branding/favicon",
        headers=academia["owner"],
        files={"favicon": ("favicon.png", _png((32, 32)), "image/png")},
    )

    response = client.delete(
        "/api/v1/management/branding/reset-assets",
        headers=academia["owner"],
        params={"asset": "favicon"},
    )
    assert response.status_code in (200, 204), response.text

    atual = _data(client.get("/api/v1/management/branding", headers=academia["owner"]))
    assert not atual.get("favicon_url"), "o reset tem de limpar a URL gravada"


def test_reset_completo_limpa_os_assets(client: TestClient, academia):
    response = client.delete("/api/v1/management/branding/reset-assets", headers=academia["owner"])
    assert response.status_code in (200, 204), response.text


# ── Endpoint público ──


def test_marca_publica_por_slug_dispensa_login(client: TestClient, academia):
    """O app resolve a marca antes de ter usuário — precisa ser anônimo."""
    client.patch(
        "/api/v1/management/branding",
        headers=academia["owner"],
        json={"app_name": "Marca Pública", "primary_color_hex": "#0C6C76"},
    )

    client.cookies.clear()
    response = client.get(f"/api/v1/branding/public/{academia['slug']}")
    assert response.status_code == 200, response.text

    dados = _data(response)
    assert dados["app_name"] == "Marca Pública"
    assert dados["primary_color_hex"] == "#0C6C76"


def test_marca_publica_nao_vaza_dado_interno(client: TestClient, academia):
    """É endpoint anônimo: não pode expor o dono nem ids internos."""
    client.cookies.clear()
    response = client.get(f"/api/v1/branding/public/{academia['slug']}")
    dados = _data(response)

    assert "owner_user_id" not in dados, dados.keys()


def test_upload_exige_tenant(client: TestClient, academia):
    sem_tenant = {k: v for k, v in academia["owner"].items() if k != "X-Gym-Id"}
    response = client.post(
        "/api/v1/management/branding/favicon",
        headers=sem_tenant,
        files={"favicon": ("favicon.png", _png((32, 32)), "image/png")},
    )
    assert response.status_code == 400, response.text
    assert _error(response)["code"] == "MISSING_TENANT"


# ── Lote de ícones: validar antes de gravar ──


def test_lote_com_arquivo_invalido_no_fim_nao_grava_nada(client: TestClient, academia):
    """Era o defeito: o 400 chegava depois de o storage já ter sido escrito.

    Os cinco arquivos eram validados e enviados um a um. Um inválido no meio da
    leva respondia 400 com os anteriores já no storage — e os caminhos são fixos
    (`brands/{gym}/app/icon-1024.png`), então o ícone que estava no ar era
    substituído por uma requisição que devolveu erro. O banco nem commitava.
    """
    from app.routers import branding as branding_router

    branding_router._storage.reset_mock()
    resposta = client.post(
        "/api/v1/management/branding/app-icons",
        headers=academia["owner"],
        files={
            "icon_1024": ("icon.png", _png((1024, 1024)), "image/png"),
            "adaptive_fg": ("nao-e-imagem.txt", b"apenas texto", "text/plain"),
        },
    )
    assert resposta.status_code == 400, resposta.text
    assert branding_router._storage.upload_and_resize.call_count == 0, (
        "o ícone 1024 foi para o storage numa requisição que devolveu 400"
    )
    assert branding_router._storage.upload_to.call_count == 0


def test_lote_com_arquivo_invalido_no_inicio_tambem_nao_grava(client: TestClient, academia):
    from app.routers import branding as branding_router

    branding_router._storage.reset_mock()
    resposta = client.post(
        "/api/v1/management/branding/app-icons",
        headers=academia["owner"],
        files={
            "icon_1024": ("script.sh", b"#!/bin/sh\n", "application/octet-stream"),
            "adaptive_fg": ("fg.png", _png((432, 432)), "image/png"),
        },
    )
    assert resposta.status_code == 400, resposta.text
    assert branding_router._storage.upload_to.call_count == 0


def test_lote_com_arquivo_grande_no_fim_nao_grava_nada(client: TestClient, academia):
    from app.routers import branding as branding_router

    branding_router._storage.reset_mock()
    resposta = client.post(
        "/api/v1/management/branding/app-icons",
        headers=academia["owner"],
        files={
            "icon_192": ("icon.png", _png((192, 192)), "image/png"),
            "icon_512": ("gigante.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * (3 * 1024 * 1024), "image/png"),
        },
    )
    assert resposta.status_code == 413, resposta.text
    assert branding_router._storage.upload_to.call_count == 0


def test_lote_valido_grava_todos_os_arquivos(client: TestClient, academia):
    """Contraprova do teste acima: com tudo válido, tudo vai para o storage."""
    from app.routers import branding as branding_router

    branding_router._storage.reset_mock()
    resposta = client.post(
        "/api/v1/management/branding/app-icons",
        headers=academia["owner"],
        files={
            "icon_192": ("i192.png", _png((192, 192)), "image/png"),
            "icon_512": ("i512.png", _png((512, 512)), "image/png"),
            "adaptive_bg": ("bg.png", _png((432, 432)), "image/png"),
            "adaptive_fg": ("fg.png", _png((432, 432)), "image/png"),
        },
    )
    assert resposta.status_code == 200, resposta.text
    assert branding_router._storage.upload_to.call_count == 4
    assert {item["asset_type"] for item in _data(resposta)["uploads"]} == {
        "app_icon_192",
        "app_icon_512",
        "app_adaptive_bg",
        "app_adaptive_fg",
    }


def test_lote_sem_nenhum_arquivo_recusa_sem_bumpar_a_versao(client: TestClient, academia):
    """Requisição vazia bumpava `brand_version`, forçando todo app a rebaixar a marca."""
    antes = _data(client.get("/api/v1/management/branding", headers=academia["owner"]))["brand_version"]

    resposta = client.post("/api/v1/management/branding/app-icons", headers=academia["owner"])
    assert resposta.status_code == 400, resposta.text

    depois = _data(client.get("/api/v1/management/branding", headers=academia["owner"]))["brand_version"]
    assert depois == antes
