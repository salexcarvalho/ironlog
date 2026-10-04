"""IronLog API — Nenhuma rota nasce aberta (`SPECS.md` §4.7, `ARCHITECTURE.md`).

Uma rota que esquece a dependência de autenticação não quebra teste nenhum: ela
responde 200 e o defeito só aparece quando alguém de fora a encontra. Este
arquivo chama **todas** as rotas do OpenAPI sem credencial e exige que sejam
barradas.

O que está aberto está aqui, com o motivo escrito. A lista não cresce sem
alguém justificar — e uma rota que passe a ser protegida e continue listada
também derruba o teste, para a lista não guardar entrada morta.

A conferência é por comportamento, e não por inspeção das dependências
declaradas: a primeira tentativa desta auditoria olhou `route.dependant` e
concluiu que só a raiz estava aberta, o que era falso — as sub-dependências não
apareciam ali. Chamar e olhar o status é o que não engana.

Marcador `rbac`.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.rbac

#: Rota pública e por quê. Chave: "MÉTODO /caminho" como o OpenAPI escreve.
PUBLICAS: dict[str, str] = {
    "GET /": "raiz: nome e versão da API, sem dado de ninguém",
    "GET /api/v1/health": "health check — precisa responder antes de qualquer login",
    # O app resolve a identidade visual da academia antes de existir sessão:
    # a tela de login já aparece com a marca certa.
    "GET /api/v1/branding/public/{gym_slug}": "white-label: usada antes do login, na tela de entrada",
    "GET /api/v1/whitelabel/config/{gym_slug}": "white-label: idem, configuração por slug",
    "GET /api/v1/marketplace/professionals/{professional_id}/reviews": (
        "avaliações de profissional são públicas, como em qualquer marketplace"
    ),
    # Autenticação: exigir credencial aqui seria impedir de obtê-la.
    "POST /api/v1/auth/login": "é onde a credencial é obtida",
    "POST /api/v1/auth/register": "criação de conta",
    "POST /api/v1/auth/social-login": "login por provedor externo",
    "POST /api/v1/auth/forgot-password": "quem esqueceu a senha não tem como se autenticar",
    "POST /api/v1/auth/reset-password": "o token do e-mail é a credencial",
    # Webhook: quem chama é o provedor, que não tem credencial nossa — a origem
    # é confirmada por HMAC dentro do handler. Só entra aqui porque a suíte roda
    # em ambiente local; fora dele, sem `REVENUECAT_WEBHOOK_SECRET`, a rota
    # recusa. `POST /payments/webhook` não está nesta lista de propósito: ele
    # recusa antes de ler o corpo quando não vem cabeçalho de provedor nenhum,
    # então já é barrado por padrão.
    "POST /api/v1/premium/webhook/revenuecat": "webhook: confirmado por HMAC, não por credencial de usuário",
}

#: Rotas que fecham com 503 quando o segredo não está configurado no servidor.
#: É `fail closed` de propósito: sem `ADMIN_SECRET`, a área some em vez de
#: ficar acessível. Com o segredo configurado elas respondem 401 ou 403.
FECHAM_POR_FALTA_DE_CONFIGURACAO = "/api/v1/admin/"

BARRADO = (401, 403, 503)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _rotas() -> list[tuple[str, str]]:
    spec = app.openapi()
    return [
        (metodo.upper(), caminho)
        for caminho, operacoes in spec["paths"].items()
        for metodo in operacoes
        if metodo.upper() in ("GET", "POST", "PUT", "PATCH", "DELETE")
    ]


def test_toda_rota_nao_listada_exige_credencial(client: TestClient):
    """Rota que responde sem credencial e não está no inventário derruba isto."""
    abertas = []
    for metodo, caminho in _rotas():
        chave = f"{metodo} {caminho}"
        if chave in PUBLICAS:
            continue
        url = caminho.replace("{", "x").replace("}", "")
        resposta = client.request(metodo, url, json={})
        if resposta.status_code not in BARRADO:
            abertas.append(f"{chave} -> {resposta.status_code}")

    assert abertas == [], "rota respondendo sem credencial e sem justificativa no inventário:\n" + "\n".join(
        sorted(abertas)
    )


def test_o_inventario_de_publicas_nao_guarda_entrada_morta(client: TestClient):
    """Rota que passou a ser protegida — ou sumiu — não pode ficar listada."""
    existentes = {f"{metodo} {caminho}" for metodo, caminho in _rotas()}

    sumiram = [chave for chave in PUBLICAS if chave not in existentes]
    assert sumiram == [], f"listadas como públicas e não existem mais: {sumiram}"

    protegidas_agora = []
    for chave in PUBLICAS:
        metodo, caminho = chave.split(" ", 1)
        url = caminho.replace("{", "x").replace("}", "")
        if client.request(metodo, url, json={}).status_code in (401, 403):
            protegidas_agora.append(chave)

    assert protegidas_agora == [], (
        f"passaram a exigir credencial e continuam no inventário de públicas: {protegidas_agora}"
    )


def test_area_administrativa_fecha_sem_segredo_configurado(client: TestClient):
    """`fail closed`: sem `ADMIN_SECRET`, a área administrativa não abre."""
    administrativas = [(metodo, caminho) for metodo, caminho in _rotas() if FECHAM_POR_FALTA_DE_CONFIGURACAO in caminho]
    assert administrativas, "nenhuma rota de admin encontrada — o filtro deste teste envelheceu"

    for metodo, caminho in administrativas:
        url = caminho.replace("{", "x").replace("}", "")
        resposta = client.request(metodo, url, json={})
        assert resposta.status_code in BARRADO, f"{metodo} {caminho} respondeu {resposta.status_code} sem credencial"
