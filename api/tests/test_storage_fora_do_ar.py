"""IronLog API — storage inacessível não pode virar 500 cru.

As rotas de upload pegavam só `S3Error`, que é o que o MinIO responde quando o
pedido chegou até ele. Storage fora do ar não produz `S3Error`: o SDK esgota os
retries e levanta `MaxRetryError` do urllib3. Essa escapava — a resposta saía
fora do envelope, sem `requestId` e sem código de erro, e o dashboard, que lê o
envelope, quebrava ao tratar a falha.

`social.py` era pior: não tinha `try` nenhum, então nem o `S3Error` era tratado.
É justamente a rota de upload que recebe conteúdo de usuário final.

Marcador `contract`: é sobre o envelope de erro do API_PLAN.
"""

from __future__ import annotations

import io
import sys
import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")
pytest.importorskip("PIL")

from PIL import Image
from urllib3.exceptions import MaxRetryError

from app.main import app

pytestmark = pytest.mark.contract


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), "#0C6C76").save(buffer, "PNG")
    return buffer.getvalue()


def _storage_inacessivel() -> MaxRetryError:
    """A exceção real de um endpoint que não responde."""
    return MaxRetryError(pool=None, url="/ironlog-media?location=", reason=None)  # type: ignore[arg-type]


@pytest.fixture(scope="module")
def usuario(client: TestClient) -> dict[str, str]:
    email = f"fora-do-ar-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": "Fora do Ar", "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return {"Authorization": f"Bearer {_data(resposta)['tokens']['access_token']}"}


@pytest.fixture(scope="module")
def academia(client: TestClient, usuario) -> dict[str, str]:
    resposta = client.post(
        "/api/v1/management/gyms",
        headers=usuario,
        params={"name": "Academia Fora do Ar", "slug": f"fda-{uuid.uuid4().hex[:8]}"},
    )
    assert resposta.status_code == 200, resposta.text
    return {**usuario, "X-Gym-Id": _data(resposta)["id"]}


@pytest.fixture(scope="module")
def treino_compartilhavel(client: TestClient, usuario) -> str:
    """Um treino do próprio usuário, gravado pelo caminho que o app usa."""
    local_id = f"ws_{uuid.uuid4().hex[:12]}"
    resposta = client.post(
        "/api/v1/sync/push",
        headers=usuario,
        json={
            "operations": [
                {
                    "id": local_id,
                    "entity": "workout_session",
                    "type": "create",
                    "local_timestamp": "2026-03-10T08:45:00",
                    "data": {
                        "name": "Treino de teste",
                        "started_at": "2026-03-10T08:00:00",
                        "duration_minutes": 42,
                        "exercises": [],
                    },
                }
            ]
        },
    )
    assert resposta.status_code == 200, resposta.text
    sincronizados = _data(resposta)["synced"]
    assert sincronizados and sincronizados[0]["status"] == "ok", resposta.text
    return sincronizados[0]["server_id"]


@pytest.fixture
def storage_fora_do_ar():
    """Quebra os dois caminhos até o singleton — ligação no import e via `sys.modules`."""
    from app.routers import branding as branding_router

    alvos = {id(branding_router._storage): branding_router._storage}
    modulo = sys.modules.get("app.services.storage")
    if modulo is not None:
        alvos[id(modulo.storage)] = modulo.storage

    for alvo in alvos.values():
        alvo.upload_to.side_effect = _storage_inacessivel()
        alvo.upload_and_resize.side_effect = _storage_inacessivel()
        alvo.upload_file.side_effect = _storage_inacessivel()
    yield
    for alvo in alvos.values():
        alvo.upload_to.side_effect = None
        alvo.upload_and_resize.side_effect = None
        alvo.upload_file.side_effect = None


def _envelope_de_erro(resposta) -> None:
    """500 no envelope do API_PLAN, não a página crua do Starlette."""
    corpo = resposta.text
    assert resposta.status_code == 500, corpo
    payload = resposta.json()
    assert payload.get("success") is False, corpo
    erro = payload.get("error") or {}
    assert erro.get("code") == "INTERNAL_ERROR", corpo
    assert erro.get("message"), corpo
    # A causa técnica fica no log; a resposta não repete o endereço do storage.
    assert "ironlog-media" not in corpo, corpo


def test_avatar_responde_no_envelope(client: TestClient, usuario, storage_fora_do_ar):
    resposta = client.post(
        "/api/v1/users/me/avatar",
        headers=usuario,
        files={"avatar": ("foto.png", _png(), "image/png")},
    )
    _envelope_de_erro(resposta)


def test_logo_da_marca_responde_no_envelope(client: TestClient, academia, storage_fora_do_ar):
    resposta = client.post(
        "/api/v1/management/branding/app-logo",
        headers=academia,
        files={"logo": ("logo.png", _png(), "image/png")},
    )
    _envelope_de_erro(resposta)


def test_icones_do_app_respondem_no_envelope(client: TestClient, academia, storage_fora_do_ar):
    resposta = client.post(
        "/api/v1/management/branding/app-icons",
        headers=academia,
        files={"icon_1024": ("icon.png", _png(), "image/png")},
    )
    _envelope_de_erro(resposta)


def test_favicon_responde_no_envelope(client: TestClient, academia, storage_fora_do_ar):
    resposta = client.post(
        "/api/v1/management/branding/favicon",
        headers=academia,
        files={"favicon": ("fav.png", _png(), "image/png")},
    )
    _envelope_de_erro(resposta)


def test_imagem_de_treino_compartilhado_responde_no_envelope(
    client: TestClient, usuario, treino_compartilhavel, storage_fora_do_ar
):
    """A rota que não tinha `try` nenhum — nem para `S3Error`."""
    resposta = client.post(
        f"/api/v1/social/workouts/{treino_compartilhavel}/share",
        headers=usuario,
        data={"caption": "sem storage"},
        files={"image": ("treino.png", _png(), "image/png")},
    )
    _envelope_de_erro(resposta)
