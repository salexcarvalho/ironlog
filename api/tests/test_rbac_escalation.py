"""IronLog API — Escalada de privilégio na matriz de permissões.

A matriz padrão (`app/core/seed_permissions.py`) concede `permissions:write` ao
papel `manager`. Duas rotas escrevem na tabela de permissões:

- `PUT /management/permissions/matrix` — tem um segundo gate:
  `if tenant_ctx.role != "owner": 403`.
- `POST /management/permissions` — **não tinha**. Validava só o papel do corpo.

Com isso, um manager criava a linha que quisesse, para o papel que quisesse,
inclusive concedendo a si mesmo o que a matriz reserva ao dono. As duas rotas
escrevem a mesma tabela e discordavam sobre quem pode.

Fechado o gate de dono, sobrou o buraco maior. `SPECS.md` §4.3 define
`permissions` com `id, role, resource, action` e **sem `gym_id`** — ao contrário
de toda tabela vizinha na mesma seção. É catálogo de plataforma de propósito: o
mapa papel → capacidade é o mesmo em toda academia, e a dimensão de tenant vem
de `gym_memberships.role` (§4.4). `core/tenant.py` confirma: lê a matriz
filtrando só por `role`.

Só que as rotas de escrita exigiam ser dono da **academia ativa**, e criar
academia é aberto a qualquer usuário autenticado. Reproduzido: um usuário
recém-registrado cria a própria academia, escreve `manager:audit:delete` e a
linha passa a valer para todas as outras academias da plataforma. A rota de
lote, que apaga os papéis tocados antes de recriar, esvaziava o papel `manager`
de todo mundo de uma vez.

Escrever num catálogo de plataforma pede superusuário de plataforma, não dono de
tenant.

`.claude/rules.md` trata isolamento e RBAC como invioláveis, e `SPECS.md` §4.7
marca `rbac` como bloqueador de release.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.rbac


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


def _vincular(user_id: str, gym_id: str, papel: str) -> None:
    """Cria a associação direto no banco — não há rota para adicionar membro."""
    from app.core.database import async_session_factory
    from app.models.gym import GymMembershipModel
    from tests.conftest import run_async

    async def _inserir():
        async with async_session_factory() as sessao:
            sessao.add(
                GymMembershipModel(
                    id=f"gm_{uuid.uuid4().hex[:12]}",
                    user_id=user_id,
                    gym_id=gym_id,
                    role=papel,
                )
            )
            await sessao.commit()

    run_async(_inserir())


@pytest.fixture(scope="module")
def academia(client: TestClient) -> dict:
    dono, dono_id = _registrar(client, "EscDono")
    slug = f"escalada-{uuid.uuid4().hex[:8]}"
    resposta = client.post(
        "/api/v1/management/gyms",
        headers=dono,
        params={"name": "Academia Escalada", "slug": slug},
    )
    assert resposta.status_code == 200, resposta.text
    gym_id = _data(resposta)["id"]

    gerente, gerente_id = _registrar(client, "EscGerente")
    _vincular(gerente_id, gym_id, "manager")

    return {
        "gym_id": gym_id,
        "dono": {**dono, "X-Gym-Id": gym_id},
        "gerente": {**gerente, "X-Gym-Id": gym_id},
        "dono_id": dono_id,
    }


def _criar_permissao(client: TestClient, headers: dict, papel: str, recurso: str, acao: str):
    return client.post(
        "/api/v1/management/permissions",
        headers=headers,
        json={"role": papel, "resource": recurso, "action": acao},
    )


# ── Escalada ──


def test_gerente_nao_concede_permissao_a_si_mesmo(client: TestClient, academia):
    """O caminho da escalada: manager tem `permissions:write` na matriz.

    Sem o gate de papel, ele criava a linha que quisesse — inclusive
    `manager:members:delete`, que a matriz reserva ao dono — e passava a poder
    remover alunos.
    """
    resposta = _criar_permissao(client, academia["gerente"], "manager", "members", "delete")

    assert resposta.status_code == 403, resposta.text


def test_gerente_nao_concede_permissao_ao_papel_de_dono(client: TestClient, academia):
    resposta = _criar_permissao(client, academia["gerente"], "owner", "qualquer", "write")

    assert resposta.status_code == 403, resposta.text


def test_gerente_nao_remove_permissao(client: TestClient, academia):
    """Remover também altera a matriz: rebaixar o dono é o inverso da escalada."""
    listagem = client.get("/api/v1/management/permissions", headers=academia["gerente"])
    if listagem.status_code != 200:
        pytest.skip(f"listagem indisponível: {listagem.status_code}")

    itens = _data(listagem)
    alvo = next((p for p in itens if isinstance(p, dict) and p.get("id")), None)
    if alvo is None:
        pytest.skip("nenhuma permissão para tentar remover")

    resposta = client.delete(f"/api/v1/management/permissions/{alvo['id']}", headers=academia["gerente"])
    assert resposta.status_code == 403, resposta.text


def test_gerente_nao_reescreve_a_matriz_inteira(client: TestClient, academia):
    """Contraprova: esta rota já tinha o gate, e continua tendo."""
    resposta = client.put(
        "/api/v1/management/permissions/matrix",
        headers=academia["gerente"],
        json={"manager": {"members": ["delete"]}},
    )

    assert resposta.status_code == 403, resposta.text


# ── Nem o dono escreve num catálogo de plataforma ──


def _virar_superusuario(user_id: str) -> None:
    """Mesmo efeito de `app/scripts/grant_superadmin.py`."""
    from sqlmodel import Session, create_engine, select

    from app.core.config import settings
    from app.models.user import UserModel

    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        usuario = db.exec(select(UserModel).where(UserModel.id == user_id)).one()
        usuario.is_superuser = True
        db.add(usuario)
        db.commit()
    engine.dispose()


def test_dono_nao_cria_permissao(client: TestClient, academia):
    """Era o buraco: qualquer um cria academia, vira dono e reescreve a matriz de todos."""
    resposta = _criar_permissao(client, academia["dono"], "staff", f"rec{uuid.uuid4().hex[:6]}", "read")

    assert resposta.status_code == 403, resposta.text


def test_dono_nao_reescreve_a_matriz(client: TestClient, academia):
    """A rota de lote apaga os papéis tocados — esvaziava `manager` na plataforma toda."""
    resposta = client.put(
        "/api/v1/management/permissions/matrix",
        headers=academia["dono"],
        json={"staff": {"overview": ["read"]}},
    )

    assert resposta.status_code == 403, resposta.text


def test_dono_nao_remove_permissao(client: TestClient, academia):
    resposta = client.delete(
        "/api/v1/management/permissions/perm_qualquer",
        headers=academia["dono"],
    )

    assert resposta.status_code == 403, resposta.text


def test_superusuario_da_plataforma_cria_permissao(client: TestClient):
    """Contraprova: a matriz continua editável — por quem é da plataforma."""
    headers, user_id = _registrar(client, "EscSuper")
    academia_propria = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Plataforma", "slug": f"plat-{uuid.uuid4().hex[:8]}"},
    )
    assert academia_propria.status_code == 200, academia_propria.text
    _virar_superusuario(user_id)

    contexto = {**headers, "X-Gym-Id": _data(academia_propria)["id"]}
    resposta = _criar_permissao(client, contexto, "staff", f"rec{uuid.uuid4().hex[:6]}", "read")

    assert resposta.status_code in (200, 201), resposta.text


def test_papel_invalido_continua_recusado_para_o_superusuario(client: TestClient):
    """A validação de papel não pode ter sido substituída pelo gate novo."""
    headers, user_id = _registrar(client, "EscSuperPapel")
    academia_propria = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Plataforma2", "slug": f"plat2-{uuid.uuid4().hex[:8]}"},
    )
    assert academia_propria.status_code == 200, academia_propria.text
    _virar_superusuario(user_id)

    contexto = {**headers, "X-Gym-Id": _data(academia_propria)["id"]}
    resposta = _criar_permissao(client, contexto, "superadmin", "members", "delete")

    assert resposta.status_code == 422, resposta.text


# ── Isolamento ──


def test_dono_de_outra_academia_nao_mexe_nesta(client: TestClient, academia):
    estranho, estranho_id = _registrar(client, "EscEstranho")
    outra = client.post(
        "/api/v1/management/gyms",
        headers=estranho,
        params={"name": "Outra", "slug": f"outra-{uuid.uuid4().hex[:8]}"},
    )
    assert outra.status_code == 200, outra.text

    resposta = _criar_permissao(
        client,
        {**estranho, "X-Gym-Id": academia["gym_id"]},
        "manager",
        "members",
        "delete",
    )

    assert resposta.status_code in (400, 403, 404), resposta.text


# ── O alcance do buraco: a matriz é da plataforma inteira ──


def test_a_matriz_e_lida_so_por_papel_sem_filtro_de_academia(client: TestClient):
    """Contexto do gate: uma linha escrita aqui vale em toda academia.

    `SPECS.md` §4.3 define `permissions` sem `gym_id`, e `core/tenant.py` lê a
    tabela filtrando apenas por `role`. Não é descuido — é o desenho. O que
    estava errado era exigir dono de tenant para escrever nela.
    """
    from app.models.gym import PermissionModel

    assert not hasattr(PermissionModel, "gym_id"), (
        "se `permissions` ganhar `gym_id`, o gate de superusuário precisa ser revisto"
    )


def test_academia_recem_criada_nao_alcanca_a_matriz_das_outras(client: TestClient):
    """Reprodução do ataque: registrar, criar academia, reescrever a matriz de todos."""
    dono_legitimo, _ = _registrar(client, "EscVitima")
    legitima = client.post(
        "/api/v1/management/gyms",
        headers=dono_legitimo,
        params={"name": "Legitima", "slug": f"legit-{uuid.uuid4().hex[:8]}"},
    )
    assert legitima.status_code == 200, legitima.text
    contexto_legitimo = {**dono_legitimo, "X-Gym-Id": _data(legitima)["id"]}

    atacante, _ = _registrar(client, "EscAtacante")
    propria = client.post(
        "/api/v1/management/gyms",
        headers=atacante,
        params={"name": "DoAtacante", "slug": f"atk-{uuid.uuid4().hex[:8]}"},
    )
    assert propria.status_code == 200, propria.text
    contexto_atacante = {**atacante, "X-Gym-Id": _data(propria)["id"]}

    recurso = f"atk{uuid.uuid4().hex[:6]}"
    tentativa = _criar_permissao(client, contexto_atacante, "manager", recurso, "delete")
    assert tentativa.status_code == 403, tentativa.text

    matriz_da_vitima = client.get("/api/v1/management/permissions", headers=contexto_legitimo)
    assert matriz_da_vitima.status_code == 200, matriz_da_vitima.text
    assert not any(p["resource"] == recurso for p in _data(matriz_da_vitima)), (
        "linha escrita pelo atacante apareceu na matriz de outra academia"
    )


def test_lote_do_atacante_nao_esvazia_o_papel_das_outras(client: TestClient):
    """A rota de lote apaga os papéis tocados antes de recriar."""
    atacante, _ = _registrar(client, "EscLote")
    propria = client.post(
        "/api/v1/management/gyms",
        headers=atacante,
        params={"name": "LoteAtk", "slug": f"lote-{uuid.uuid4().hex[:8]}"},
    )
    assert propria.status_code == 200, propria.text

    antes = client.get("/api/v1/management/permissions?role_filter=manager", headers=dict(atacante))
    tentativa = client.put(
        "/api/v1/management/permissions/matrix",
        headers={**atacante, "X-Gym-Id": _data(propria)["id"]},
        json={"manager": {}},
    )
    assert tentativa.status_code == 403, tentativa.text
    assert antes.status_code in (200, 400, 403)


# ── A tela precisa saber o que a API decidiu ──


def test_permissions_me_diz_que_o_dono_nao_e_superusuario(client: TestClient, academia):
    """O dashboard não tinha como saber, e oferecia um botão que sempre dava 403.

    `/management/permissions/me` devolve `*:*` para dono — verdade dentro do
    tenant e mentira sobre a matriz, que é catálogo de plataforma. Sem um campo
    dizendo isso, `PermissionsModule` habilitava "Salvar Matriz" para todo dono.
    """
    resposta = client.get("/api/v1/management/permissions/me", headers=academia["dono"])

    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)
    assert corpo["permissions"] == ["*:*"]
    assert corpo["is_superuser"] is False


def test_permissions_me_marca_o_superusuario(client: TestClient):
    headers, user_id = _registrar(client, "EscMe")
    propria = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "MeSuper", "slug": f"mesuper-{uuid.uuid4().hex[:8]}"},
    )
    assert propria.status_code == 200, propria.text
    _virar_superusuario(user_id)

    contexto = {**headers, "X-Gym-Id": _data(propria)["id"]}
    resposta = client.get("/api/v1/management/permissions/me", headers=contexto)

    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["is_superuser"] is True


def test_permissions_me_marca_quem_nao_e_dono(client: TestClient, academia):
    """Papel sem coringa também precisa do campo — a tela lê o mesmo objeto."""
    resposta = client.get("/api/v1/management/permissions/me", headers=academia["gerente"])

    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)
    assert corpo["is_superuser"] is False
    assert "*:*" not in corpo["permissions"]
