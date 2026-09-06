"""IronLog API — a outra metade da varredura: parâmetro de caminho e escrita.

`test_varredura_de_rotas.py` cobre GET sem parâmetro. Sobram as duas superfícies
onde mora o dano: rota com `{id}` — 40 delas, 49 operações — e rota de escrita —
77 operações.

São dois enganos clássicos e nenhum aparece em teste de caminho feliz:

1. **Identificador que não existe.** A rota busca, recebe `None` e segue usando:
   `AttributeError` vira 500. A resposta certa é 404 (ou 403, quando dizer que
   não existe já seria vazamento).
2. **Corpo ausente ou vazio.** Validação incompleta deixa o `KeyError` acontecer
   lá dentro. A resposta certa é 422.

Como na varredura irmã, o que se afirma é estreito: **nada de 500/502/504**.
Quem pode o quê é assunto dos testes de RBAC; aqui só se cobra que a aplicação
não quebre.

O id usado não existe em lugar nenhum, então nada é apagado por engano. As
poucas rotas que agem sem parâmetro trabalham sobre a academia descartável
criada pela fixture.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.smoke

# Formato plausível, dono inexistente: passa por validação de formato e falha na
# busca, que é exatamente o caminho que se quer exercitar.
ID_INEXISTENTE = "zzzzzzzzzzzz"

QUEBRAS = {500, 502, 504}

IGNORADAS = {"/api/v1/docs", "/api/v1/redoc", "/api/v1/openapi.json", "/docs/oauth2-redirect"}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    corpo = response.json()
    return corpo["data"] if isinstance(corpo, dict) and "data" in corpo else corpo


@pytest.fixture(scope="module")
def dono(client: TestClient) -> dict[str, str]:
    email = f"escrita-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": "Varredura Escrita", "email": email, "password": "securePassword123!"},
    )
    assert registro.status_code in (200, 201), registro.text
    headers = {"Authorization": f"Bearer {_data(registro)['tokens']['access_token']}"}

    academia = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Academia Escrita", "slug": f"escrita-{uuid.uuid4().hex[:8]}"},
    )
    assert academia.status_code == 200, academia.text
    return {**headers, "X-Gym-Id": _data(academia)["id"]}


def _operacoes(com_parametro: bool, metodos: set[str]) -> list[tuple[str, str]]:
    caminhos = app.openapi()["paths"]
    return sorted(
        (caminho, metodo)
        for caminho, operacoes in caminhos.items()
        if caminho not in IGNORADAS and (("{" in caminho) == com_parametro)
        for metodo in operacoes
        if metodo in metodos
    )


def _com_id_falso(caminho: str) -> str:
    partes = []
    for trecho in caminho.split("/"):
        partes.append(ID_INEXISTENTE if trecho.startswith("{") else trecho)
    return "/".join(partes)


COM_PARAMETRO = _operacoes(True, {"get", "post", "put", "patch", "delete"})
ESCRITA_SEM_PARAMETRO = _operacoes(False, {"post", "put", "patch", "delete"})


def test_a_extracao_encontra_as_duas_superficies():
    """Se a leitura da OpenAPI mudar, os testes abaixo passariam vazios."""
    assert len(COM_PARAMETRO) > 40, f"só {len(COM_PARAMETRO)} operações com parâmetro"
    assert len(ESCRITA_SEM_PARAMETRO) > 20, f"só {len(ESCRITA_SEM_PARAMETRO)} operações de escrita"


@pytest.mark.parametrize(("caminho", "metodo"), COM_PARAMETRO, ids=lambda v: v)
def test_identificador_inexistente_nao_estoura(client: TestClient, dono, caminho: str, metodo: str):
    """404 é resposta; `AttributeError: 'NoneType'` virando 500 não é."""
    resposta = client.request(metodo.upper(), _com_id_falso(caminho), headers=dono, json={})

    assert resposta.status_code not in QUEBRAS, (
        f"{metodo.upper()} {caminho} -> {resposta.status_code}: {resposta.text[:400]}"
    )


@pytest.mark.parametrize(("caminho", "metodo"), ESCRITA_SEM_PARAMETRO, ids=lambda v: v)
def test_corpo_vazio_nao_estoura(client: TestClient, dono, caminho: str, metodo: str):
    """Corpo faltando é 422. Se virar 500, falta validação antes do uso."""
    resposta = client.request(metodo.upper(), caminho, headers=dono, json={})

    assert resposta.status_code not in QUEBRAS, (
        f"{metodo.upper()} {caminho} -> {resposta.status_code}: {resposta.text[:400]}"
    )


# Webhook é servidor-para-servidor: não há navegador para forjar requisição, e
# quem chama não tem como carregar cookie. A autenticação dele é o HMAC do
# RevenueCat, que `test_premium_webhook*` cobre — inclusive a recusa quando o
# segredo não está configurado fora de ambiente local.
SEM_CSRF_POR_DESENHO = {"/api/v1/premium/webhook/revenuecat"}


@pytest.mark.contract
def test_escrita_por_cookie_exige_csrf():
    """A descrição da própria OpenAPI promete isto, e nada verificava.

    O CSRF é aplicado dentro de `get_current_user`, então qualquer rota de
    escrita que autentique por outro caminho fica de fora sem ninguém perceber.
    Esta varredura pergunta a todas de uma vez.

    Sessão por cookie e nenhum header CSRF: nada pode ser aceito.
    """
    from app.core.config import settings

    if not (settings.auth_cookie_enabled and settings.auth_cookie_csrf_enabled):
        pytest.skip("cookie/CSRF desligado nesta configuração")

    with TestClient(app) as navegador:
        email = f"csrf-{uuid.uuid4().hex[:8]}@example.com"
        navegador.post(
            "/api/v1/auth/register",
            json={"name": "Csrf", "email": email, "password": "securePassword123!"},
        )
        login = navegador.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "securePassword123!"},
        )
        assert login.status_code == 200, login.text
        token_csrf = navegador.cookies.get(settings.auth_cookie_csrf_name)
        assert token_csrf, "login não entregou cookie de CSRF"

        # A academia é criada com o token, para provar que o caminho legítimo
        # funciona — sem isso o teste passaria mesmo se tudo estivesse quebrado.
        academia = navegador.post(
            "/api/v1/management/gyms",
            params={"name": "Academia Csrf", "slug": f"csrf-{uuid.uuid4().hex[:8]}"},
            headers={settings.auth_cookie_csrf_header: token_csrf},
        )
        assert academia.status_code == 200, academia.text
        contexto = {"X-Gym-Id": _data(academia)["id"]}

        aceitas = []
        for caminho, metodo in ESCRITA_SEM_PARAMETRO:
            if caminho in SEM_CSRF_POR_DESENHO:
                continue
            resposta = navegador.request(metodo.upper(), caminho, json={}, headers=contexto)
            if resposta.status_code < 300:
                aceitas.append(f"{metodo.upper()} {caminho} -> {resposta.status_code}")

    assert not aceitas, "escrita aceita por cookie sem header CSRF:\n" + "\n".join(aceitas)


@pytest.fixture(scope="module")
def anonimo():
    """Cliente sem credencial, um por módulo.

    Era um `TestClient(app)` novo dentro de cada teste parametrizado, e cada
    construção roda o `lifespan` inteiro — schema, seeds de referência, seeds de
    runtime. No CI isso custava ~2,1s por teste; só nesta varredura eram
    minutos gastos semeando o mesmo banco de novo. O motivo do cliente próprio
    era o cookie de sessão que a app grava, e para isso basta limpar os cookies
    antes de cada requisição.
    """
    with TestClient(app) as cliente:
        yield cliente


@pytest.mark.parametrize(("caminho", "metodo"), ESCRITA_SEM_PARAMETRO, ids=lambda v: v)
def test_escrita_anonima_nao_estoura(anonimo: TestClient, caminho: str, metodo: str):
    """Sem credencial a resposta é 401/403/422 — o traceback continua proibido."""
    anonimo.cookies.clear()
    resposta = anonimo.request(metodo.upper(), caminho, json={})

    assert resposta.status_code not in QUEBRAS, (
        f"{metodo.upper()} {caminho} -> {resposta.status_code}: {resposta.text[:400]}"
    )
