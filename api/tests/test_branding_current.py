"""IronLog API — `GET /branding/current`, a marca que o app carrega no boot.

`RuntimeBrandingNotifier.load()` no app chama esta rota e lê o resultado em
`RuntimeBranding.fromApiPayload`. Ela existe em `whitelabel.py` e não tinha
nenhum teste: o white-label é o produto que a academia contrata e ninguém
verificava se ele chegava ao aplicativo.

O modo de falha aqui é silencioso por construção. O `load` faz
`if (statusCode != 200) return;` e cada campo ausente vira `null` no app, que
então cai no padrão do IronLog — sem erro, sem log, sem tela quebrada. Um
campo renomeado na API apagaria a marca de todos os clientes e o sintoma seria
"o app está com a cor errada".

Daí o teste parametrizado sobre os nomes de campo: ele é o contrato.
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


def _criar_academia(client: TestClient, headers: dict, nome: str) -> tuple[str, str]:
    slug = f"{nome.lower().replace(' ', '-')}-{uuid.uuid4().hex[:8]}"
    resposta = client.post("/api/v1/management/gyms", headers=headers, params={"name": nome, "slug": slug})
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["id"], slug


def _configurar_marca(client: TestClient, headers: dict, gym_id: str, **campos) -> dict:
    resposta = client.patch(
        "/api/v1/management/branding",
        headers={**headers, "X-Gym-Id": gym_id},
        json=campos,
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


def _marca_atual(client: TestClient, headers: dict) -> dict:
    resposta = client.get("/api/v1/branding/current", headers=headers)
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


@pytest.fixture(scope="module")
def academia(client: TestClient) -> dict:
    headers = _registrar(client, "MarcaAtual")
    gym_id, slug = _criar_academia(client, headers, "Academia Titan")
    _configurar_marca(
        client,
        headers,
        gym_id,
        app_name="Titan Fitness",
        primary_color_hex="#0C6C76",
        secondary_color_hex="#1A2B3C",
        support_url="https://titan.example/suporte",
        onboarding_message="Bem-vindo à Titan",
    )
    return {"headers": headers, "gym_id": gym_id, "slug": slug}


# ── Contrato com o app ──


@pytest.mark.parametrize(
    "campo",
    [
        "app_name",
        "primary_color_hex",
        "secondary_color_hex",
        "gym_id",
        "gym_name",
        "gym_slug",
        "logo_url",
        "support_url",
        "onboarding_message",
        "dashboard_logo_url",
        "dashboard_logo_2x_url",
        "favicon_url",
        "app_logo_url",
        "app_logo_2x_url",
        "app_icon_1024_url",
        "app_icon_192_url",
        "app_icon_512_url",
        "app_adaptive_bg_url",
        "app_adaptive_fg_url",
        "brand_version",
    ],
)
def test_resposta_tem_todo_campo_que_o_app_le(client: TestClient, academia, campo: str):
    """Cada nome aqui é lido literalmente por `RuntimeBranding.fromApiPayload`.

    Um que suma da resposta vira `null` no app e cai no padrão do IronLog sem
    erro nenhum — a academia perde a marca e o sintoma não aponta para a API.
    """
    assert campo in _marca_atual(client, academia["headers"]), sorted(_marca_atual(client, academia["headers"]))


def test_devolve_a_marca_da_academia_do_usuario(client: TestClient, academia):
    dados = _marca_atual(client, academia["headers"])

    assert dados["app_name"] == "Titan Fitness"
    assert dados["primary_color_hex"] == "#0C6C76"
    assert dados["secondary_color_hex"] == "#1A2B3C"
    assert dados["gym_name"] == "Academia Titan"
    assert dados["gym_slug"] == academia["slug"]
    assert dados["gym_id"] == academia["gym_id"]


def test_traz_suporte_e_onboarding(client: TestClient, academia):
    """A resposta pública por slug não expõe estes dois; esta rota sim.

    Sem eles a tela de onboarding fica com o texto genérico e o botão de
    suporte aponta para lugar nenhum.
    """
    dados = _marca_atual(client, academia["headers"])

    assert dados["support_url"] == "https://titan.example/suporte"
    assert dados["onboarding_message"] == "Bem-vindo à Titan"


def test_as_cores_saem_no_formato_que_o_app_aceita(client: TestClient, academia):
    """`fromApiPayload` valida com `^#[0-9A-F]{6}$` e descarta o que não casar.

    Um formato diferente aqui não dá erro: a cor simplesmente volta a ser a
    laranja padrão do IronLog.
    """
    import re

    dados = _marca_atual(client, academia["headers"])
    for campo in ("primary_color_hex", "secondary_color_hex"):
        assert re.match(r"^#[0-9A-Fa-f]{6}$", dados[campo]), f"{campo}={dados[campo]}"


def test_versao_da_marca_acompanha_a_mudanca(client: TestClient, academia):
    """O app usa `brand_version` para saber quando rebaixar os assets em cache."""
    antes = _marca_atual(client, academia["headers"])["brand_version"]

    _configurar_marca(client, academia["headers"], academia["gym_id"], app_name=f"Titan {uuid.uuid4().hex[:4]}")

    assert _marca_atual(client, academia["headers"])["brand_version"] != antes


# ── Resolução da academia ──


def test_header_de_tenant_escolhe_entre_duas_academias(client: TestClient):
    """Quem é dono de duas academias precisa poder apontar qual."""
    headers = _registrar(client, "MarcaDupla")
    gym_a, _ = _criar_academia(client, headers, "Academia A")
    gym_b, _ = _criar_academia(client, headers, "Academia B")
    _configurar_marca(client, headers, gym_a, app_name="App da A")
    _configurar_marca(client, headers, gym_b, app_name="App da B")

    assert _marca_atual(client, {**headers, "X-Gym-Id": gym_a})["app_name"] == "App da A"
    assert _marca_atual(client, {**headers, "X-Gym-Id": gym_b})["app_name"] == "App da B"


def test_sem_header_usa_a_primeira_academia(client: TestClient, academia):
    assert _marca_atual(client, academia["headers"])["gym_id"] == academia["gym_id"]


def test_usuario_sem_academia_recebe_o_padrao_do_ironlog(client: TestClient):
    """Plano individual é caso normal, não erro.

    Devolver 404 aqui faria o app manter o estado anterior — que na troca de
    conta seria a marca da academia do usuário anterior.
    """
    headers = _registrar(client, "MarcaSemAcademia")
    dados = _marca_atual(client, headers)

    assert dados["app_name"] == "IronLog"
    assert dados["gym_id"] is None
    assert dados["primary_color_hex"] == "#FF6B35"


def test_academia_sem_marca_configurada_usa_o_nome_da_academia(client: TestClient):
    """Melhor o nome da academia que "IronLog" para quem já é de uma academia."""
    headers = _registrar(client, "MarcaNaoConfig")
    gym_id, slug = _criar_academia(client, headers, "Academia Crua")

    dados = _marca_atual(client, headers)
    assert dados["app_name"] == "Academia Crua"
    assert dados["gym_id"] == gym_id
    assert dados["gym_slug"] == slug
    assert dados["brand_version"] == "v1"


# ── Isolamento ──


def test_rota_exige_autenticacao(client: TestClient):
    """Diferente da rota por slug, esta resolve a academia pelo token."""
    client.cookies.clear()
    resposta = client.get("/api/v1/branding/current")
    assert resposta.status_code in (401, 403), resposta.text


def test_tenant_alheio_no_header_nao_vaza_a_marca(client: TestClient, academia):
    """Sem membership, o `X-Gym-Id` de outra academia tem de ser ignorado.

    O usuário cai na própria academia (ou no padrão), nunca na alheia — senão
    bastaria adivinhar um id para descobrir a marca de qualquer cliente.
    """
    estranho = _registrar(client, "MarcaEstranho")

    dados = _marca_atual(client, {**estranho, "X-Gym-Id": academia["gym_id"]})

    assert dados["gym_id"] != academia["gym_id"]
    assert dados["app_name"] != "Titan Fitness"


def test_membro_comum_enxerga_a_marca(client: TestClient, academia):
    """A rota é para o app do aluno, não para o painel de gestão.

    `/management/branding` exige papel de gestão; se esta exigisse o mesmo,
    nenhum aluno veria a marca da própria academia.

    A associação é criada direto no banco porque **a API não tem rota para
    adicionar membro a uma academia** — `GymMembershipModel` só nasce quando
    alguém cria a academia, como dono. Listar, editar e remover membro existem;
    criar, não. O `DASHBOARD_PLAN.md` descreve o escopo entregue como
    "List/edit", então isso é lacuna de produto e não regressão.
    """
    import uuid as _uuid

    from app.core.database import async_session_factory
    from app.models.gym import GymMembershipModel
    from tests.conftest import run_async

    aluno = _registrar(client, "MarcaAluno")
    user_id = _data(client.get("/api/v1/users/me", headers=aluno))["id"]

    async def _vincular():
        async with async_session_factory() as sessao:
            sessao.add(
                GymMembershipModel(
                    id=f"gm_{_uuid.uuid4().hex[:12]}",
                    user_id=user_id,
                    gym_id=academia["gym_id"],
                    role="staff",
                )
            )
            await sessao.commit()

    run_async(_vincular())

    dados = _marca_atual(client, aluno)
    # `app_name` é mutado pelo teste de `brand_version`; o que identifica a
    # academia e não muda são o id e o slug.
    assert dados["gym_id"] == academia["gym_id"]
    assert dados["gym_slug"] == academia["slug"]
    assert dados["primary_color_hex"] == "#0C6C76"


def test_dono_de_duas_academias_configura_marca_nas_duas(client: TestClient):
    """Rede e franquia: o mesmo dono precisa de marca em cada unidade.

    `owner_user_id` era UNIQUE em `gym_brandings`, então a segunda academia
    estourava com IntegrityError — 500 na cara do cliente. A chave real sempre
    foi `gym_slug`; a migration 013 tira a unicidade do dono.
    """
    headers = _registrar(client, "MarcaRede")
    gym_a, _ = _criar_academia(client, headers, "Unidade Centro")
    gym_b, _ = _criar_academia(client, headers, "Unidade Sul")

    _configurar_marca(client, headers, gym_a, app_name="Centro App", primary_color_hex="#111111")
    _configurar_marca(client, headers, gym_b, app_name="Sul App", primary_color_hex="#222222")

    assert _marca_atual(client, {**headers, "X-Gym-Id": gym_a})["app_name"] == "Centro App"
    assert _marca_atual(client, {**headers, "X-Gym-Id": gym_b})["app_name"] == "Sul App"


def test_marca_legada_do_dono_continua_respondendo(client: TestClient):
    """`/whitelabel/config/me` assume uma marca por usuário.

    Sem o UNIQUE, a consulta por dono podia devolver duas linhas e levantar
    `MultipleResultsFound`. Ela passou a ordenar por criação e pegar a
    primeira — a rota legada continua determinística.
    """
    headers = _registrar(client, "MarcaLegado")
    gym_a, _ = _criar_academia(client, headers, "Legado Um")
    gym_b, _ = _criar_academia(client, headers, "Legado Dois")
    _configurar_marca(client, headers, gym_a, app_name="Primeira")
    _configurar_marca(client, headers, gym_b, app_name="Segunda")

    resposta = client.get("/api/v1/whitelabel/config/me", headers=headers)
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["app_name"] == "Primeira", "tem de ser determinístico, não estourar"
