"""IronLog API — Avaliações de profissionais do marketplace.

`rating_avg` e `rating_count` existiam em `professional_profiles` desde o
começo. Eram serializados para o app, exibidos como estrelas e usados para
ordenar a vitrine — e **nenhum código os escrevia**. Todo profissional
aparecia com 0.0 para sempre, e o `ORDER BY rating_count DESC` da listagem
ordenava por uma coluna constante.

`API_PLAN.md` §8.1 prevê `GET /professionals/:id/reviews`, que não existia.

A regra que mais importa aqui é o vínculo: só avalia quem teve consultoria.
Sem ela, qualquer conta avaliaria qualquer profissional e a nota — que ordena
a vitrine — viraria alvo fácil.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.contract


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _registrar(client: TestClient, prefixo: str) -> tuple[dict[str, str], str]:
    email = f"{prefixo}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    dados = _data(resposta)
    return {"Authorization": f"Bearer {dados['tokens']['access_token']}"}, dados["user"]["id"]


def _criar_profissional(client: TestClient, nome: str) -> dict:
    headers, user_id = _registrar(client, nome)
    resposta = client.post(
        "/api/v1/marketplace/professionals/me",
        headers=headers,
        json={"display_name": nome, "headline": "Treinador", "specialties": ["Hipertrofia"]},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return {"headers": headers, "user_id": user_id, "id": _data(resposta)["id"]}


def _virar_cliente(client: TestClient, profissional: dict, prefixo: str) -> dict:
    """Abre uma consultoria — é o vínculo que habilita avaliar."""
    headers, user_id = _registrar(client, prefixo)
    resposta = client.post(
        "/api/v1/consultations",
        headers=headers,
        json={"professional_id": profissional["id"], "plan": "single_session", "topic": "Treino"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return {"headers": headers, "user_id": user_id}


def _avaliar(client: TestClient, cliente: dict, profissional_id: str, nota: int, comentario: str | None = None):
    return client.post(
        f"/api/v1/marketplace/professionals/{profissional_id}/reviews",
        headers=cliente["headers"],
        json={"rating": nota, "comment": comentario},
    )


def _avaliacoes(client: TestClient, profissional_id: str) -> dict:
    resposta = client.get(f"/api/v1/marketplace/professionals/{profissional_id}/reviews")
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


def _perfil(client: TestClient, profissional: dict) -> dict:
    resposta = client.get(f"/api/v1/marketplace/professionals/{profissional['id']}")
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


# ── Vínculo obrigatório ──


def test_quem_nunca_teve_consultoria_nao_avalia(client: TestClient):
    """Sem esta regra, a nota que ordena a vitrine seria alvo fácil."""
    profissional = _criar_profissional(client, "ProfSemVinculo")
    estranho, _ = _registrar(client, "Estranho")

    resposta = client.post(
        f"/api/v1/marketplace/professionals/{profissional['id']}/reviews",
        headers=estranho,
        json={"rating": 1},
    )

    assert resposta.status_code == 403, resposta.text
    assert _perfil(client, profissional)["rating_count"] == 0


def test_profissional_nao_avalia_o_proprio_perfil(client: TestClient):
    profissional = _criar_profissional(client, "ProfAutoAvalia")

    resposta = client.post(
        f"/api/v1/marketplace/professionals/{profissional['id']}/reviews",
        headers=profissional["headers"],
        json={"rating": 5},
    )

    assert resposta.status_code == 400, resposta.text


def test_avaliar_exige_autenticacao(client: TestClient):
    profissional = _criar_profissional(client, "ProfAnon")
    client.cookies.clear()

    resposta = client.post(
        f"/api/v1/marketplace/professionals/{profissional['id']}/reviews",
        json={"rating": 5},
    )
    assert resposta.status_code in (401, 403), resposta.text


def test_profissional_inexistente_devolve_404(client: TestClient):
    cliente, _ = _registrar(client, "ClienteFantasma")

    resposta = client.post(
        "/api/v1/marketplace/professionals/prof_que_nao_existe/reviews",
        headers=cliente,
        json={"rating": 5},
    )
    assert resposta.status_code == 404, resposta.text


# ── Gravação e agregado ──


def test_avaliacao_atualiza_a_nota_do_perfil(client: TestClient):
    """Antes desta rodada o perfil ficava em 0.0 independentemente de tudo."""
    profissional = _criar_profissional(client, "ProfNota")
    cliente = _virar_cliente(client, profissional, "ClienteNota")

    assert _perfil(client, profissional)["rating_avg"] == 0.0

    resposta = _avaliar(client, cliente, profissional["id"], 5, "Excelente")
    assert resposta.status_code in (200, 201), resposta.text

    perfil = _perfil(client, profissional)
    assert perfil["rating_avg"] == 5.0
    assert perfil["rating_count"] == 1


def test_a_media_e_calculada_sobre_todas_as_notas(client: TestClient):
    profissional = _criar_profissional(client, "ProfMedia")
    for i, nota in enumerate([5, 4, 3]):
        cliente = _virar_cliente(client, profissional, f"ClienteMedia{i}")
        assert _avaliar(client, cliente, profissional["id"], nota).status_code in (200, 201)

    perfil = _perfil(client, profissional)
    assert perfil["rating_count"] == 3
    assert perfil["rating_avg"] == 4.0


def test_reavaliar_substitui_em_vez_de_somar(client: TestClient):
    """Um cliente, uma nota. Somar deixaria a média manipulável por repetição."""
    profissional = _criar_profissional(client, "ProfReavalia")
    cliente = _virar_cliente(client, profissional, "ClienteReavalia")

    _avaliar(client, cliente, profissional["id"], 1, "Não gostei")
    _avaliar(client, cliente, profissional["id"], 5, "Mudei de ideia")

    perfil = _perfil(client, profissional)
    assert perfil["rating_count"] == 1, "a segunda avaliação criou uma linha nova"
    assert perfil["rating_avg"] == 5.0


def test_a_media_cai_quando_a_nota_e_rebaixada(client: TestClient):
    """A média é recalculada das linhas, não acumulada — senão editar só somaria."""
    profissional = _criar_profissional(client, "ProfQueda")
    a = _virar_cliente(client, profissional, "ClienteQuedaA")
    b = _virar_cliente(client, profissional, "ClienteQuedaB")

    _avaliar(client, a, profissional["id"], 5)
    _avaliar(client, b, profissional["id"], 5)
    assert _perfil(client, profissional)["rating_avg"] == 5.0

    _avaliar(client, a, profissional["id"], 1)

    assert _perfil(client, profissional)["rating_avg"] == 3.0


@pytest.mark.parametrize("nota", [0, 6, -1, 100])
def test_nota_fora_de_1_a_5_e_recusada(client: TestClient, nota: int):
    profissional = _criar_profissional(client, f"ProfFaixa{abs(nota)}")
    cliente = _virar_cliente(client, profissional, f"ClienteFaixa{abs(nota)}")

    resposta = _avaliar(client, cliente, profissional["id"], nota)

    assert resposta.status_code == 422, resposta.text
    assert _perfil(client, profissional)["rating_count"] == 0


def test_comentario_e_opcional(client: TestClient):
    profissional = _criar_profissional(client, "ProfSemComentario")
    cliente = _virar_cliente(client, profissional, "ClienteSemComentario")

    resposta = _avaliar(client, cliente, profissional["id"], 4)

    assert resposta.status_code in (200, 201), resposta.text
    assert _data(resposta)["comment"] is None


def test_comentario_so_com_espaco_vira_nulo(client: TestClient):
    profissional = _criar_profissional(client, "ProfEspaco")
    cliente = _virar_cliente(client, profissional, "ClienteEspaco")

    resposta = _avaliar(client, cliente, profissional["id"], 4, "   ")

    assert _data(resposta)["comment"] is None


# ── Listagem ──


def test_listagem_e_publica(client: TestClient):
    """É o sinal de confiança da vitrine: quem ainda não tem conta precisa ver."""
    profissional = _criar_profissional(client, "ProfPublico")
    cliente = _virar_cliente(client, profissional, "ClientePublico")
    _avaliar(client, cliente, profissional["id"], 5, "Ótimo")

    client.cookies.clear()
    resposta = client.get(f"/api/v1/marketplace/professionals/{profissional['id']}/reviews")

    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["total"] == 1


def test_profissional_sem_avaliacao_devolve_lista_vazia(client: TestClient):
    profissional = _criar_profissional(client, "ProfVazio")

    dados = _avaliacoes(client, profissional["id"])

    assert dados["items"] == []
    assert dados["total"] == 0
    assert dados["rating_avg"] == 0.0


def test_listagem_traz_o_autor_da_avaliacao(client: TestClient):
    profissional = _criar_profissional(client, "ProfAutor")
    cliente = _virar_cliente(client, profissional, "ClienteAutor")
    _avaliar(client, cliente, profissional["id"], 5, "Muito bom")

    item = _avaliacoes(client, profissional["id"])["items"][0]

    assert item["author"]["id"] == cliente["user_id"]
    assert item["comment"] == "Muito bom"
    assert item["rating"] == 5


def test_listagem_vem_da_mais_recente_para_a_mais_antiga(client: TestClient):
    profissional = _criar_profissional(client, "ProfOrdem")
    for i in range(3):
        cliente = _virar_cliente(client, profissional, f"ClienteOrdem{i}")
        _avaliar(client, cliente, profissional["id"], 5, f"comentario {i}")

    itens = _avaliacoes(client, profissional["id"])["items"]

    assert [i["comment"] for i in itens] == ["comentario 2", "comentario 1", "comentario 0"]


def test_listagem_pagina(client: TestClient):
    profissional = _criar_profissional(client, "ProfPagina")
    for i in range(3):
        cliente = _virar_cliente(client, profissional, f"ClientePagina{i}")
        _avaliar(client, cliente, profissional["id"], 5)

    resposta = client.get(
        f"/api/v1/marketplace/professionals/{profissional['id']}/reviews",
        params={"page": 2, "page_size": 2},
    )
    dados = _data(resposta)

    assert dados["total"] == 3, "o total é do conjunto todo, não da página"
    assert len(dados["items"]) == 1


def test_listagem_de_profissional_inexistente_devolve_404(client: TestClient):
    resposta = client.get("/api/v1/marketplace/professionals/prof_inexistente/reviews")
    assert resposta.status_code == 404, resposta.text


def test_avaliacao_de_um_profissional_nao_aparece_no_outro(client: TestClient):
    a = _criar_profissional(client, "ProfIsolA")
    b = _criar_profissional(client, "ProfIsolB")
    cliente = _virar_cliente(client, a, "ClienteIsol")
    _avaliar(client, cliente, a["id"], 5, "so do A")

    assert _avaliacoes(client, b["id"])["total"] == 0
    assert _perfil(client, b)["rating_count"] == 0


# ── Vitrine ──


def test_a_ordenacao_da_vitrine_deixa_de_ser_inerte(client: TestClient):
    """A listagem ordena por `rating_count DESC`.

    Enquanto nada escrevia a coluna, ela era constante zero e a ordenação não
    ordenava nada.
    """
    profissional = _criar_profissional(client, "ProfVitrine")
    for i in range(2):
        cliente = _virar_cliente(client, profissional, f"ClienteVitrine{i}")
        _avaliar(client, cliente, profissional["id"], 5)

    resposta = client.get("/api/v1/marketplace/professionals", params={"q": "ProfVitrine"})
    assert resposta.status_code == 200, resposta.text

    itens = _data(resposta)
    lista = itens if isinstance(itens, list) else itens.get("items", [])
    alvo = next((p for p in lista if p["id"] == profissional["id"]), None)
    assert alvo is not None, f"perfil não apareceu na vitrine: {lista}"
    assert alvo["rating_count"] == 2
    assert alvo["rating_avg"] == 5.0
