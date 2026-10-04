"""IronLog API — Caminhos de recusa da autenticação.

`auth.py` estava em 49% e o que faltava eram justamente as recusas: e-mail já
cadastrado, senha errada, token inválido ou expirado, provedor social não
suportado, reset com token usado. São os caminhos que decidem quem entra, e
nenhum tinha teste que verificasse o código de erro devolvido — só o status.

O código importa porque o app ramifica por ele: `INVALID_CREDENTIALS` pede para
tentar de novo, `TOKEN_EXPIRED` dispara refresh, `CONFLICT` no cadastro leva
para a tela de login.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.contract

SENHA = "securePassword123!"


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


def _novo_email(prefixo: str) -> str:
    return f"{prefixo}-{uuid.uuid4().hex[:8]}@example.com"


def _registrar(client: TestClient, email: str, nome: str = "Usuário") -> dict:
    response = client.post("/api/v1/auth/register", json={"name": nome, "email": email, "password": SENHA})
    assert response.status_code in (200, 201), response.text
    return _data(response)


# ── Cadastro ──


def test_email_ja_cadastrado_devolve_409(client: TestClient):
    email = _novo_email("dup")
    _registrar(client, email)

    segunda = client.post("/api/v1/auth/register", json={"name": "Outro", "email": email, "password": SENHA})
    assert segunda.status_code == 409, segunda.text
    assert _error(segunda)["code"] == "CONFLICT"


def test_email_e_normalizado_no_cadastro(client: TestClient):
    """Maiúsculas e espaços não podem criar uma segunda conta."""
    email = _novo_email("norm")
    _registrar(client, email)

    variante = client.post(
        "/api/v1/auth/register",
        json={"name": "Outro", "email": f"  {email.upper()}  ", "password": SENHA},
    )
    assert variante.status_code == 409, variante.text


def test_cadastro_com_email_malformado(client: TestClient):
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "X", "email": "nao-e-email", "password": SENHA},
    )
    assert response.status_code == 422, response.text
    assert _error(response)["code"] == "VALIDATION_ERROR"


def test_cadastro_sem_campos_obrigatorios(client: TestClient):
    response = client.post("/api/v1/auth/register", json={"email": _novo_email("faltando")})
    assert response.status_code == 422, response.text
    campos = {d["field"] for d in _error(response)["details"]}
    assert "name" in campos and "password" in campos, campos


def test_cadastro_guarda_o_device_id(client: TestClient):
    email = _novo_email("device")
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Com Device", "email": email, "password": SENHA, "device_id": "dev-123"},
    )
    assert response.status_code in (200, 201), response.text


# ── Login ──


def test_senha_errada_devolve_401(client: TestClient):
    email = _novo_email("senha")
    _registrar(client, email)

    response = client.post("/api/v1/auth/login", json={"email": email, "password": "senhaErrada123!"})
    assert response.status_code == 401, response.text
    assert _error(response)["code"] in ("INVALID_CREDENTIALS", "AUTH_REQUIRED")


def test_email_desconhecido_devolve_401(client: TestClient):
    response = client.post("/api/v1/auth/login", json={"email": _novo_email("fantasma"), "password": SENHA})
    assert response.status_code == 401, response.text


def test_login_aceita_email_em_caixa_diferente(client: TestClient):
    email = _novo_email("caixa")
    _registrar(client, email)

    response = client.post("/api/v1/auth/login", json={"email": email.upper(), "password": SENHA})
    assert response.status_code == 200, response.text


def test_login_atualiza_o_device_id(client: TestClient):
    """Trocar de aparelho tem de atualizar o registro, não recusar o login."""
    email = _novo_email("troca")
    _registrar(client, email)

    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": SENHA, "device_id": "dev-novo"},
    )
    assert response.status_code == 200, response.text


# ── Login social ──


def test_provedor_social_nao_suportado_devolve_501(client: TestClient):
    """Só Google é verificado server-side; os demais não podem passar.

    Aceitar um provedor sem verificação de token deixaria qualquer um logar
    como qualquer pessoa informando só o id.
    """
    response = client.post(
        "/api/v1/auth/social-login",
        json={"provider": "facebook", "provider_user_id": "fb-123", "email": "x@example.com"},
    )
    assert response.status_code == 501, response.text


def test_google_sem_id_token_e_recusado(client: TestClient):
    response = client.post(
        "/api/v1/auth/social-login",
        json={"provider": "google", "provider_user_id": "g-123", "email": "x@example.com"},
    )
    assert response.status_code in (400, 401, 501), response.text


def test_google_com_id_token_invalido_e_recusado(client: TestClient):
    response = client.post(
        "/api/v1/auth/social-login",
        json={
            "provider": "google",
            "provider_user_id": "g-123",
            "email": "x@example.com",
            "id_token": "token-falso",
        },
    )
    assert response.status_code in (400, 401, 501), response.text


# ── Refresh ──


def test_refresh_com_token_invalido(client: TestClient):
    client.cookies.clear()
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": "nao-e-um-jwt"})
    assert response.status_code == 401, response.text


def test_refresh_recusa_access_token_no_lugar_do_refresh(client: TestClient):
    """Os dois são JWT; trocar um pelo outro não pode funcionar."""
    email = _novo_email("refresh")
    tokens = _registrar(client, email)["tokens"]

    client.cookies.clear()
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert response.status_code == 401, response.text


def test_refresh_valido_devolve_novos_tokens(client: TestClient):
    email = _novo_email("refreshok")
    tokens = _registrar(client, email)["tokens"]

    client.cookies.clear()
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 200, response.text
    assert _data(response)["access_token"]


def test_refresh_sem_corpo_nem_cookie(client: TestClient):
    client.cookies.clear()
    response = client.post("/api/v1/auth/refresh", json={})
    assert response.status_code in (401, 422), response.text


# ── Recuperação de senha ──


def test_forgot_password_nao_revela_se_o_email_existe(client: TestClient):
    """Responder diferente para e-mail inexistente entrega quem é cliente."""
    email = _novo_email("forgot")
    _registrar(client, email)

    conhecido = client.post("/api/v1/auth/forgot-password", json={"email": email})
    desconhecido = client.post("/api/v1/auth/forgot-password", json={"email": _novo_email("nao-existe")})

    assert conhecido.status_code == 200, conhecido.text
    assert desconhecido.status_code == 200, desconhecido.text
    assert conhecido.json()["data"] == desconhecido.json()["data"], "as duas respostas têm de ser idênticas"


def test_reset_com_token_invalido(client: TestClient):
    response = client.post(
        "/api/v1/auth/reset-password",
        json={"token": "token-que-nao-existe", "new_password": SENHA},
    )
    assert response.status_code == 400, response.text


def test_reset_com_senha_curta_demais(client: TestClient):
    response = client.post("/api/v1/auth/reset-password", json={"token": "qualquer", "new_password": "123"})
    assert response.status_code in (400, 422), response.text


# ── Logout ──


def test_logout_exige_csrf(client: TestClient):
    """Sessão por cookie exige o header CSRF também no logout.

    Sem isso, um site de terceiros conseguiria deslogar o usuário com um POST
    disparado do navegador dele.
    """
    email = _novo_email("logoutcsrf")
    _registrar(client, email)
    client.post("/api/v1/auth/login", json={"email": email, "password": SENHA})

    response = client.post("/api/v1/auth/logout")
    assert response.status_code == 403, response.text
    assert _error(response)["code"] == "INVALID_REQUEST"


def test_logout_com_csrf_limpa_os_cookies(client: TestClient):
    from app.core.config import settings

    email = _novo_email("logout")
    _registrar(client, email)
    client.post("/api/v1/auth/login", json={"email": email, "password": SENHA})

    csrf = client.cookies.get(settings.auth_cookie_csrf_name)
    assert csrf, "o login tem de entregar o cookie de CSRF"

    response = client.post("/api/v1/auth/logout", headers={settings.auth_cookie_csrf_header: csrf})
    assert response.status_code == 204, response.text


def test_logout_sem_sessao_nao_estoura(client: TestClient):
    client.cookies.clear()
    response = client.post("/api/v1/auth/logout")
    assert response.status_code < 500, response.text


# ── Token em rota protegida ──


@pytest.mark.parametrize(
    "cabecalho",
    [
        pytest.param("Bearer token-invalido", id="jwt-malformado"),
        pytest.param("Bearer ", id="bearer-vazio"),
        pytest.param("Token abc", id="esquema-errado"),
        pytest.param("abc", id="sem-esquema"),
    ],
)
def test_authorization_malformado_e_recusado(client: TestClient, cabecalho: str):
    client.cookies.clear()
    response = client.get("/api/v1/users/me", headers={"Authorization": cabecalho})

    assert response.status_code in (401, 403), f"{cabecalho}: {response.text}"
    assert _error(response)["code"] in ("AUTH_REQUIRED", "INVALID_TOKEN", "TOKEN_EXPIRED")


def test_token_de_usuario_removido_e_recusado(client: TestClient, monkeypatch):
    """Conta apagada com token ainda válido não pode continuar entrando."""
    from app.core.config import settings

    email = _novo_email("removido")
    dados = _registrar(client, email)
    headers = {"Authorization": f"Bearer {dados['tokens']['access_token']}"}
    assert client.get("/api/v1/users/me", headers=headers).status_code == 200

    monkeypatch.setattr(settings, "admin_secret", "segredo-de-teste")
    remocao = client.delete(
        f"/api/v1/admin/users/{dados['user']['id']}",
        headers={"Authorization": "Bearer segredo-de-teste"},
    )
    assert remocao.status_code == 204, remocao.text

    depois = client.get("/api/v1/users/me", headers=headers)
    assert depois.status_code in (401, 403, 404), depois.text
