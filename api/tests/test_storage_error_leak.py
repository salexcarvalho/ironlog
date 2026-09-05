"""IronLog API — O erro do storage ia inteiro para o cliente.

Oito rotas de upload faziam `detail=f"Erro ao salvar X: {exc}"` com o `S3Error`
do MinIO. A mensagem dele é assim:

    S3 operation failed; code: InvalidAccessKeyId, message: The Access Key Id
    you provided does not exist in our records., resource: /ironlog-media,
    request_id: 18D26E908D4EE2F0, host_id: dd9025bab4ad..., bucket_name:
    ironlog-media

Nome do bucket, recurso, `request_id`, `host_id` e o código da falha — que
distingue credencial inválida de bucket ausente de acesso negado. Tudo isso ia
para quem disparasse o upload; no caso do avatar, qualquer usuário autenticado.

A regra virou `app.core.errors.storage_error`: detalhe completo no log do
servidor, mensagem genérica na resposta.
"""

from __future__ import annotations

import io
import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")
pytest.importorskip("PIL")

from minio.error import S3Error
from PIL import Image

from app.main import app

pytestmark = pytest.mark.contract

#: Fragmentos que a mensagem do MinIO carrega e não podem sair na resposta.
SEGREDOS = ("ironlog-media", "InvalidAccessKeyId", "18D26E908D4EE2F0", "host_id", "request_id")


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


def _erro_do_minio() -> S3Error:
    return S3Error(
        code="InvalidAccessKeyId",
        message="The Access Key Id you provided does not exist in our records.",
        resource="/ironlog-media",
        request_id="18D26E908D4EE2F0",
        host_id="dd9025bab4ad464b049177c95eb6ebf374d3b3fd1af9251148b658df7ac2e3e8",
        response=None,
        bucket_name="ironlog-media",
    )


@pytest.fixture(scope="module")
def usuario(client: TestClient) -> dict[str, str]:
    email = f"storage-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": "Storage", "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    dados = _data(resposta)
    return {"Authorization": f"Bearer {dados['tokens']['access_token']}"}


@pytest.fixture(scope="module")
def academia(client: TestClient, usuario) -> dict[str, str]:
    resposta = client.post(
        "/api/v1/management/gyms",
        headers=usuario,
        params={"name": "Academia Storage", "slug": f"stg-{uuid.uuid4().hex[:8]}"},
    )
    assert resposta.status_code == 200, resposta.text
    return {**usuario, "X-Gym-Id": _data(resposta)["id"]}


@pytest.fixture
def storage_quebrado():
    """Faz o storage falhar como o MinIO falha, com a mensagem real dele.

    Há dois jeitos de alcançar o singleton, e na suíte completa eles não são o
    mesmo objeto: `branding.py` faz `from app.services.storage import storage`
    no topo, ligando no momento do import; `users.py` e `management.py` fazem o
    import dentro da função, lendo `sys.modules` a cada chamada. Como algo ao
    longo da suíte troca a entrada de `sys.modules`, quebrar só um dos dois faz
    metade dos testes passar por acidente — foi o que aconteceu na primeira
    versão deste arquivo.
    """
    import sys

    from app.routers import branding as branding_router

    alvos = {id(branding_router._storage): branding_router._storage}
    modulo = sys.modules.get("app.services.storage")
    if modulo is not None:
        alvos[id(modulo.storage)] = modulo.storage

    for alvo in alvos.values():
        alvo.upload_to.side_effect = _erro_do_minio()
        alvo.upload_and_resize.side_effect = _erro_do_minio()
    yield
    for alvo in alvos.values():
        alvo.upload_to.side_effect = None
        alvo.upload_and_resize.side_effect = None


def _sem_vazamento(resposta) -> None:
    corpo = resposta.text
    assert resposta.status_code == 500, corpo
    for segredo in SEGREDOS:
        assert segredo not in corpo, f"{segredo!r} vazou na resposta: {corpo}"


def test_avatar_nao_vaza_o_erro_do_minio(client: TestClient, usuario, storage_quebrado):
    """A rota mais exposta: qualquer usuário autenticado dispara o upload."""
    resposta = client.post(
        "/api/v1/users/me/avatar",
        headers=usuario,
        files={"avatar": ("foto.png", _png(), "image/png")},
    )
    _sem_vazamento(resposta)


def test_logo_da_marca_nao_vaza_o_erro_do_minio(client: TestClient, academia, storage_quebrado):
    resposta = client.post(
        "/api/v1/management/branding/app-logo",
        headers=academia,
        files={"logo": ("logo.png", _png(), "image/png")},
    )
    _sem_vazamento(resposta)


def test_icones_do_app_nao_vazam_o_erro_do_minio(client: TestClient, academia, storage_quebrado):
    resposta = client.post(
        "/api/v1/management/branding/app-icons",
        headers=academia,
        files={"icon_1024": ("icon.png", _png(), "image/png")},
    )
    _sem_vazamento(resposta)


def test_favicon_nao_vaza_o_erro_do_minio(client: TestClient, academia, storage_quebrado):
    resposta = client.post(
        "/api/v1/management/branding/favicon",
        headers=academia,
        files={"favicon": ("fav.png", _png(), "image/png")},
    )
    _sem_vazamento(resposta)


def test_a_resposta_ainda_diz_o_que_falhou(client: TestClient, usuario, storage_quebrado):
    """Genérico não é mudo: o usuário precisa saber o que tentar de novo."""
    resposta = client.post(
        "/api/v1/users/me/avatar",
        headers=usuario,
        files={"avatar": ("foto.png", _png(), "image/png")},
    )
    assert "avatar" in resposta.text.lower()


def test_o_detalhe_completo_vai_para_o_log(client: TestClient, usuario, storage_quebrado, caplog):
    """O detalhe não some — muda de lugar, para onde serve para depurar."""
    import logging

    with caplog.at_level(logging.ERROR, logger="ironlog"):
        client.post(
            "/api/v1/users/me/avatar",
            headers=usuario,
            files={"avatar": ("foto.png", _png(), "image/png")},
        )
    registrado = "\n".join(record.getMessage() for record in caplog.records)
    assert "InvalidAccessKeyId" in registrado or "ironlog-media" in registrado, registrado
