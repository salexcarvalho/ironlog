"""IronLog API — Upload de avatar do usuário.

`POST /users/me/avatar` estava com 5% do corpo coberto: 21 linhas — validação
de tipo, limite de tamanho, gravação e atualização do perfil — que nenhum teste
executava.

É a mesma família de rota que já rendeu um defeito nesta auditoria: os oito
uploads de marca respondiam 500 porque faltava `await` no
`UploadFile.read()`. Aqui o `await` está no lugar; o que não estava é o
tratamento de `content_type`.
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

pytestmark = pytest.mark.contract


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


def _registrar(client: TestClient, prefixo: str) -> dict[str, str]:
    email = f"{prefixo}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return {"Authorization": f"Bearer {_data(resposta)['tokens']['access_token']}"}


def _png(size: tuple[int, int] = (256, 256)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, "#FF6B35").save(buffer, "PNG")
    return buffer.getvalue()


def _enviar(client: TestClient, headers: dict, nome: str, conteudo: bytes, tipo: str):
    return client.post(
        "/api/v1/users/me/avatar",
        headers=headers,
        files={"avatar": (nome, conteudo, tipo)},
    )


# ── Caminho feliz ──


def test_png_e_aceito_e_grava_a_url_no_perfil(client: TestClient):
    headers = _registrar(client, "AvatarOk")
    assert _data(client.get("/api/v1/users/me", headers=headers))["avatar_url"] is None

    resposta = _enviar(client, headers, "foto.png", _png(), "image/png")
    assert resposta.status_code == 200, resposta.text

    assert _data(client.get("/api/v1/users/me", headers=headers))["avatar_url"]


@pytest.mark.parametrize(
    ("nome", "tipo"),
    [("foto.jpg", "image/jpeg"), ("foto.png", "image/png"), ("foto.webp", "image/webp")],
)
def test_os_tres_formatos_permitidos_passam(client: TestClient, nome: str, tipo: str):
    headers = _registrar(client, f"AvatarFmt{tipo[-4:]}")

    resposta = _enviar(client, headers, nome, _png(), tipo)
    assert resposta.status_code == 200, resposta.text


def test_reenviar_substitui_o_avatar(client: TestClient):
    """O nome do objeto é derivado do id do usuário: um avatar por conta."""
    headers = _registrar(client, "AvatarTroca")
    _enviar(client, headers, "primeira.png", _png(), "image/png")
    primeira = _data(client.get("/api/v1/users/me", headers=headers))["avatar_url"]

    resposta = _enviar(client, headers, "segunda.png", _png((64, 64)), "image/png")
    assert resposta.status_code == 200, resposta.text

    assert _data(client.get("/api/v1/users/me", headers=headers))["avatar_url"] == primeira


# ── Validação ──


def test_tipo_nao_permitido_e_recusado(client: TestClient):
    headers = _registrar(client, "AvatarTipo")

    resposta = _enviar(client, headers, "planilha.csv", b"a,b\n1,2", "text/csv")

    assert resposta.status_code == 400, resposta.text
    assert _error(resposta)["code"] == "INVALID_REQUEST"


def test_png_com_content_type_generico_e_aceito(client: TestClient):
    """Navegador e cliente HTTP mandam `application/octet-stream` com frequência.

    A rota de marca já tratava esse caso caindo para a extensão; esta recusava
    um PNG legítimo por causa do cabeçalho, e o usuário via "tipo de arquivo
    inválido" ao enviar um arquivo que é válido.
    """
    headers = _registrar(client, "AvatarOctet")

    resposta = _enviar(client, headers, "foto.png", _png(), "application/octet-stream")

    assert resposta.status_code == 200, resposta.text


def test_extensao_tambem_precisa_ser_de_imagem(client: TestClient):
    """O fallback não pode abrir a porta: extensão inválida continua recusada."""
    headers = _registrar(client, "AvatarExtRuim")

    resposta = _enviar(client, headers, "script.sh", b"#!/bin/sh\n", "application/octet-stream")

    assert resposta.status_code == 400, resposta.text


def test_arquivo_grande_demais_e_recusado(client: TestClient):
    headers = _registrar(client, "AvatarGrande")
    grande = b"\x89PNG\r\n\x1a\n" + b"\x00" * (6 * 1024 * 1024)

    resposta = _enviar(client, headers, "gigante.png", grande, "image/png")

    assert resposta.status_code == 413, resposta.text


def test_arquivo_no_limite_passa(client: TestClient):
    """Borda: 5 MB é o máximo, e o teste é `>`, então exatamente 5 MB passa."""
    headers = _registrar(client, "AvatarLimite")
    no_limite = b"\x89PNG\r\n\x1a\n" + b"\x00" * (5 * 1024 * 1024 - 8)

    resposta = _enviar(client, headers, "limite.png", no_limite, "image/png")

    assert resposta.status_code == 200, resposta.text


def test_arquivo_vazio_nao_estoura(client: TestClient):
    headers = _registrar(client, "AvatarVazio")

    resposta = _enviar(client, headers, "vazio.png", b"", "image/png")

    assert resposta.status_code < 500, resposta.text


# ── Segurança ──


def test_upload_exige_autenticacao(client: TestClient):
    client.cookies.clear()

    resposta = client.post(
        "/api/v1/users/me/avatar",
        files={"avatar": ("foto.png", _png(), "image/png")},
    )
    assert resposta.status_code in (401, 403), resposta.text


def test_o_avatar_vai_para_o_usuario_do_token(client: TestClient):
    """O caminho do objeto vem do token, não do payload."""
    alice = _registrar(client, "AvatarAlice")
    bob = _registrar(client, "AvatarBob")

    _enviar(client, alice, "alice.png", _png(), "image/png")

    assert _data(client.get("/api/v1/users/me", headers=bob))["avatar_url"] is None


def test_nome_de_arquivo_com_caminho_nao_escapa_da_pasta(client: TestClient):
    """O nome do objeto é montado com o id do usuário; o cliente só dá a extensão.

    Um nome como `../../etc/passwd.png` não pode virar caminho de gravação.
    """
    headers = _registrar(client, "AvatarPath")

    resposta = _enviar(client, headers, "../../etc/passwd.png", _png(), "image/png")

    assert resposta.status_code == 200, resposta.text
    url = _data(client.get("/api/v1/users/me", headers=headers))["avatar_url"]
    assert ".." not in url, url
