"""IronLog API — Detalhe de template da comunidade e escopo de acesso.

`API_PLAN.md` §7.2 especifica `GET /community/templates/:id` e a rota não
existia: dava para listar, publicar e clonar, mas não para ver o conteúdo antes
de clonar.

Sobre escopo: a comunidade é **pública**. `API_PLAN.md` §7.2 não tem noção de
academia, e a listagem entrega os templates de qualquer academia a quem passar
o `gym_id`. O `gym_id` é etiqueta de origem, não controle de acesso — clonar
template de outra academia é comportamento coberto por teste desde antes desta
rodada.

O que a moderação restringe é o **não aprovado**, e é isso que o acesso por id
precisava passar a respeitar.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.tenant


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _registrar(client: TestClient, prefixo: str) -> dict[str, str]:
    email = f"{prefixo}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return {"Authorization": f"Bearer {_data(resposta)['tokens']['access_token']}"}


def _criar_academia(client: TestClient, headers: dict, nome: str) -> str:
    resposta = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": nome, "slug": f"{nome.lower()}-{uuid.uuid4().hex[:8]}"},
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["id"]


def _aprovar(client: TestClient, dono: dict, gym_id: str, template_id: str) -> None:
    """Template publicado nasce `pending`; a academia é quem aprova.

    O fluxo de moderação é deliberado — sem aprovar, nada aparece na vitrine.
    """
    resposta = client.post(
        f"/api/v1/management/community-templates/{template_id}/approve",
        headers={**dono, "X-Gym-Id": gym_id},
    )
    assert resposta.status_code == 200, resposta.text


def _publicar(client: TestClient, headers: dict, nome: str) -> str:
    """Publica um template **global**.

    `PublishCommunityTemplateRequest` não tem campo de academia: tudo que passa
    por esta rota nasce global. Template de academia só existe pelo caminho de
    gestão — ver `_publicar_da_academia`.
    """
    resposta = client.post(
        "/api/v1/community/templates",
        headers=headers,
        json={
            "name": nome,
            "description": "Publicado no teste",
            "payload": {
                "category": "Hipertrofia",
                "intensity": "Intermediário",
                "exercises": [
                    {"exercise_id": "ex_bench_barbell", "order_index": 0, "default_reps": 10, "default_sets": 4},
                ],
            },
        },
    )
    assert resposta.status_code in (200, 201), resposta.text
    return _data(resposta)["id"]


def _publicar_da_academia(client: TestClient, dono: dict, gym_id: str, nome: str) -> str:
    """Cria um template da academia e o publica na comunidade com escopo.

    É o único caminho que gera `gym_id` preenchido: o dono cria o modelo em
    `/management/workout-templates` e o publica de lá.
    """
    tenant = {**dono, "X-Gym-Id": gym_id}
    criado = client.post(
        "/api/v1/management/workout-templates",
        headers=tenant,
        json={
            "name": nome,
            "description": "Da casa",
            "exercises": [{"exercise_id": "ex_bench_barbell", "order_index": 0}],
        },
    )
    assert criado.status_code in (200, 201), criado.text
    template_id = _data(criado)["id"]

    publicado = client.post(
        f"/api/v1/management/workout-templates/{template_id}/publish",
        headers=tenant,
    )
    assert publicado.status_code in (200, 201), publicado.text
    return publicado.json()["community_template_id"]


def _detalhe(client: TestClient, headers: dict, template_id: str):
    return client.get(f"/api/v1/community/templates/{template_id}", headers=headers)


# ── Rota nova ──


def test_rota_de_detalhe_existe(client: TestClient):
    """Antes desta rodada isto era 404 por não haver rota."""
    autor = _registrar(client, "ComAutor")
    template_id = _publicar(client, autor, "Treino Global")

    assert _detalhe(client, autor, template_id).status_code == 200


def test_detalhe_traz_os_exercicios(client: TestClient):
    """É a razão de a rota existir: ver o conteúdo antes de clonar."""
    autor = _registrar(client, "ComExercicios")
    template_id = _publicar(client, autor, "Treino com Exercícios")

    dados = _data(_detalhe(client, autor, template_id))

    assert [e["exercise_id"] for e in dados["exercises"]] == ["ex_bench_barbell"]
    assert dados["category"] == "Hipertrofia"
    assert dados["intensity"] == "Intermediário"


def test_detalhe_traz_o_autor(client: TestClient):
    autor = _registrar(client, "ComAutorNome")
    template_id = _publicar(client, autor, "Treino Autoral")

    dados = _data(_detalhe(client, autor, template_id))

    assert dados["author"]["name"] == "ComAutorNome"


def test_template_inexistente_devolve_404(client: TestClient):
    headers = _registrar(client, "ComInexistente")

    assert _detalhe(client, headers, "tpl_que_nao_existe").status_code == 404


def test_detalhe_exige_autenticacao(client: TestClient):
    autor = _registrar(client, "ComAnon")
    template_id = _publicar(client, autor, "Treino Anônimo")

    client.cookies.clear()
    resposta = client.get(f"/api/v1/community/templates/{template_id}")
    assert resposta.status_code in (401, 403), resposta.text


# ── Escopo ──


def test_template_global_aprovado_e_visivel_para_qualquer_um(client: TestClient):
    autor = _registrar(client, "ComGlobalAutor")
    gym_id = _criar_academia(client, autor, "AcademiaGlobal")
    template_id = _publicar(client, autor, "Treino Público")
    _aprovar(client, autor, gym_id, template_id)

    outro = _registrar(client, "ComGlobalOutro")
    assert _detalhe(client, outro, template_id).status_code == 200


def test_template_pendente_nao_e_visivel_para_terceiros(client: TestClient):
    """Moderação: o que ainda não foi aprovado não circula."""
    autor = _registrar(client, "ComPendenteAutor")
    template_id = _publicar(client, autor, "Treino Pendente")

    outro = _registrar(client, "ComPendenteOutro")
    assert _detalhe(client, outro, template_id).status_code == 404


def test_template_de_academia_aprovado_e_publico(client: TestClient):
    """A comunidade é pública, e o `gym_id` marca a origem, não o acesso.

    A listagem já entrega os templates de qualquer academia a quem passar o
    `gym_id`; o detalhe segue a mesma regra, senão as duas rotas diriam coisas
    diferentes sobre o mesmo template.
    """
    dono = _registrar(client, "ComDono")
    gym_id = _criar_academia(client, dono, "AcademiaPrivada")
    template_id = _publicar_da_academia(client, dono, gym_id, "Treino da Casa")
    _aprovar(client, dono, gym_id, template_id)

    estranho = _registrar(client, "ComEstranho")
    assert _detalhe(client, estranho, template_id).status_code == 200


def test_o_autor_enxerga_o_proprio_template(client: TestClient):
    """Inclusive antes da aprovação — senão não acompanha o que publicou."""
    dono = _registrar(client, "ComDonoProprio")
    gym_id = _criar_academia(client, dono, "AcademiaDoAutor")
    template_id = _publicar_da_academia(client, dono, gym_id, "Meu Treino")

    assert _detalhe(client, dono, template_id).status_code == 200


# ── Clone ──


def test_clone_de_template_global_aprovado_funciona(client: TestClient):
    autor = _registrar(client, "ComCloneAutor")
    gym_id = _criar_academia(client, autor, "AcademiaClone")
    template_id = _publicar(client, autor, "Treino Clonável")
    _aprovar(client, autor, gym_id, template_id)

    cliente = _registrar(client, "ComCloneCliente")
    resposta = client.post(f"/api/v1/community/templates/{template_id}/clone", headers=cliente)

    assert resposta.status_code in (200, 201), resposta.text


def test_clone_de_template_de_academia_por_terceiro_e_permitido(client: TestClient):
    """Contraprova de escopo: publicar na comunidade é tornar público.

    Está aqui porque é fácil confundir `gym_id` com controle de acesso e
    "corrigir" isso — quebrando um fluxo que a spec §7.2 e o teste de
    integração já descreviam.
    """
    dono = _registrar(client, "ComCloneDono")
    gym_id = _criar_academia(client, dono, "AcademiaFechada")
    template_id = _publicar_da_academia(client, dono, gym_id, "Treino Exclusivo")
    _aprovar(client, dono, gym_id, template_id)

    estranho = _registrar(client, "ComCloneEstranho")
    resposta = client.post(f"/api/v1/community/templates/{template_id}/clone", headers=estranho)

    assert resposta.status_code in (200, 201), resposta.text


def test_clone_de_template_pendente_e_recusado(client: TestClient):
    """A moderação é o que de fato restringe: sem aprovação, não circula."""
    dono = _registrar(client, "ComClonePendente")
    gym_id = _criar_academia(client, dono, "AcademiaPendente")
    template_id = _publicar_da_academia(client, dono, gym_id, "Treino Não Aprovado")

    estranho = _registrar(client, "ComCloneOutro")
    resposta = client.post(f"/api/v1/community/templates/{template_id}/clone", headers=estranho)

    assert resposta.status_code == 403, resposta.text


def test_o_dono_clona_o_proprio_template_de_academia(client: TestClient):
    """Contraprova: a correção não pode ter travado quem é da casa."""
    dono = _registrar(client, "ComCloneCasa")
    gym_id = _criar_academia(client, dono, "AcademiaDaCasa")
    template_id = _publicar_da_academia(client, dono, gym_id, "Treino Interno")
    _aprovar(client, dono, gym_id, template_id)

    resposta = client.post(f"/api/v1/community/templates/{template_id}/clone", headers=dono)
    assert resposta.status_code in (200, 201), resposta.text


def test_clone_de_template_inexistente_devolve_404(client: TestClient):
    headers = _registrar(client, "ComCloneFantasma")

    resposta = client.post("/api/v1/community/templates/tpl_fantasma/clone", headers=headers)
    assert resposta.status_code == 404, resposta.text


# ── Listagem continua funcionando ──


def test_listagem_traz_o_template_global_aprovado(client: TestClient):
    autor = _registrar(client, "ComListagem")
    gym_id = _criar_academia(client, autor, "AcademiaLista")
    nome = f"Treino Listado {uuid.uuid4().hex[:6]}"
    template_id = _publicar(client, autor, nome)
    _aprovar(client, autor, gym_id, template_id)

    resposta = client.get("/api/v1/community/templates", headers=autor)
    assert resposta.status_code == 200, resposta.text

    nomes = [t["name"] for t in _data(resposta)]
    assert nome in nomes


def test_listagem_global_nao_traz_template_de_academia(client: TestClient):
    """Sem `gym_id` na busca, só os globais aparecem.

    Não é isolamento: passando `scope=gym&gym_id=<id>` qualquer um lista os da
    academia. É filtro de origem.
    """
    dono = _registrar(client, "ComListaDono")
    gym_id = _criar_academia(client, dono, "AcademiaOculta")
    nome = f"Treino Oculto {uuid.uuid4().hex[:6]}"
    _aprovar(client, dono, gym_id, _publicar_da_academia(client, dono, gym_id, nome))

    estranho = _registrar(client, "ComListaEstranho")
    global_ = client.get("/api/v1/community/templates", headers=estranho)
    assert nome not in [t["name"] for t in _data(global_)]

    por_gym = client.get(
        f"/api/v1/community/templates?scope=gym&gym_id={gym_id}",
        headers=estranho,
    )
    assert nome in [t["name"] for t in _data(por_gym)], "o filtro por academia é público"
