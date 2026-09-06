"""IronLog API — nenhuma rota pode responder 5xx para requisição bem formada.

A suíte testa rota por rota, o que só cobre rota que alguém lembrou de testar.
Foi assim que `GET /management/muscle-groups` ficou respondendo **500** — `no
such column` — sem ninguém ver: existia teste para a rota irmã do app, não para
essa. Quem achou foi o navegador, navegando por telas.

Este arquivo faz o equivalente do lado da API: pega **toda** rota GET sem
parâmetro de caminho da OpenAPI e exige que nenhuma estoure. Rota nova entra na
varredura sozinha, sem ninguém atualizar lista.

O que se afirma aqui é estreito de propósito: nada de **500**. 401, 403, 404 e
422 são respostas legítimas — a varredura não sabe quem pode o quê, e não é
papel dela saber. 501 e 503 também passam, porque neste projeto são decisão
escrita, não acidente: `/admin/*` responde 503 quando a chave não está
configurada, e `/overview/v2/*` responde 501 apontando o documento que diz que a
seção é andaime. O teste no fim do arquivo cobra que essa declaração exista.

O que a varredura não deixa passar é requisição bem formada virando traceback.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.smoke

# Rotas que mudam estado ou dependem de serviço externo mesmo em GET.
IGNORADAS = {
    "/api/v1/docs",
    "/api/v1/redoc",
    "/api/v1/openapi.json",
    "/docs/oauth2-redirect",
}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    corpo = response.json()
    return corpo["data"] if isinstance(corpo, dict) and "data" in corpo else corpo


@pytest.fixture(scope="module")
def dono(client: TestClient) -> dict[str, str]:
    """Usuário com academia própria — o contexto mais comum de leitura."""
    email = f"varredura-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": "Varredura", "email": email, "password": "securePassword123!"},
    )
    assert registro.status_code in (200, 201), registro.text
    token = _data(registro)["tokens"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    academia = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Academia Varredura", "slug": f"varredura-{uuid.uuid4().hex[:8]}"},
    )
    assert academia.status_code == 200, academia.text
    return {**headers, "X-Gym-Id": _data(academia)["id"]}


def _rotas_get_sem_parametro() -> list[str]:
    caminhos = app.openapi()["paths"]
    return sorted(
        caminho
        for caminho, metodos in caminhos.items()
        if "get" in metodos and "{" not in caminho and caminho not in IGNORADAS
    )


def test_a_varredura_encontra_rotas():
    """Se a extração quebrar, os testes abaixo passariam sem visitar nada."""
    rotas = _rotas_get_sem_parametro()
    assert len(rotas) > 40, f"só {len(rotas)} rotas — a extração da OpenAPI mudou?"


# 501 e 503 são recusas declaradas (ver docstring do módulo); 500, 502 e 504 são
# a aplicação quebrando.
QUEBRAS = {500, 502, 504}


@pytest.mark.parametrize("rota", _rotas_get_sem_parametro())
def test_rota_autenticada_nao_estoura(client: TestClient, dono, rota: str):
    resposta = client.get(rota, headers=dono)

    assert resposta.status_code not in QUEBRAS, f"{rota} -> {resposta.status_code}: {resposta.text[:400]}"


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


@pytest.mark.parametrize("rota", _rotas_get_sem_parametro())
def test_rota_anonima_nao_estoura(anonimo: TestClient, rota: str):
    """Sem credencial, a resposta certa é 401/403 — nunca traceback."""
    anonimo.cookies.clear()
    resposta = anonimo.get(rota)

    assert resposta.status_code not in QUEBRAS, f"{rota} -> {resposta.status_code}: {resposta.text[:400]}"


def test_recusa_de_5xx_vem_explicada(client: TestClient, dono):
    """501/503 passam na varredura, então precisam dizer o porquê.

    Sem isto, bastaria alguém trocar um 500 por 501 para a varredura ficar
    verde. A rota que se declara indisponível tem que dizer o motivo em texto —
    é o que separa decisão de tapume.
    """
    declaradas: list[tuple[str, int, str]] = []
    for rota in _rotas_get_sem_parametro():
        resposta = client.get(rota, headers=dono)
        if resposta.status_code in (501, 503):
            mensagem = (resposta.json().get("error") or {}).get("message") or ""
            declaradas.append((rota, resposta.status_code, mensagem))

    assert declaradas, "nenhuma rota se declara indisponível — a extração mudou?"
    for rota, codigo, mensagem in declaradas:
        assert len(mensagem) > 30, f"{rota} responde {codigo} sem explicar: {mensagem!r}"
