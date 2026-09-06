"""IronLog API — Auditoria das ações críticas de gestão (`PDR.md` FR-096).

O requisito: "Todas as ações críticas de gestão/compliance são auditadas — audit
log com ator, tenant, ação, timestamp e payload mínimo".

Metade estava feita. `_write_audit_log` existia e era chamada em exatamente três
lugares, todos do fluxo de privacidade: criar, processar e exportar pedido LGPD.
Das 24 rotas de escrita de gestão, nenhuma registrava nada — nem a que reescreve
a matriz de permissões, que decide quem pode o quê em toda a plataforma, nem as
que apagam exercício e modelo de treino.

Sem registro não há resposta para quem tirou o acesso de alguém, quem apagou o
quê, ou quando a academia trocou de configuração — que é exatamente o que um log
de auditoria existe para responder, e o que uma auditoria de LGPD pede.

O recorte de "crítica" aqui é o do próprio requisito: o que muda permissão, o
que destrói dado e o que vale para todos os membros da academia. Criar e editar
exercício não entram — são conteúdo, reversível e já versionado pelo próprio
registro.

Marcadores `tenant` e `lgpd`.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = [pytest.mark.tenant, pytest.mark.lgpd]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(resposta):
    corpo = resposta.json()
    return corpo["data"] if isinstance(corpo, dict) and "data" in corpo else corpo


def _registrar(client: TestClient, nome: str) -> tuple[dict[str, str], str]:
    email = f"{nome.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": nome, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    corpo = _data(resposta)
    return {"Authorization": f"Bearer {corpo['tokens']['access_token']}"}, corpo["user"]["id"]


def _com_academia(client: TestClient, headers: dict[str, str]) -> dict[str, str]:
    gym = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Academia Auditada", "slug": f"auditada-{uuid.uuid4().hex[:8]}"},
    )
    assert gym.status_code == 200, gym.text
    return {**headers, "X-Gym-Id": _data(gym)["id"]}


@pytest.fixture(scope="module")
def dono(client: TestClient) -> dict[str, str]:
    headers, _ = _registrar(client, "AuditDono")
    return _com_academia(client, headers)


@pytest.fixture(scope="module")
def superusuario(client: TestClient) -> dict[str, str]:
    """As rotas de permissão são da plataforma, não do tenant — exigem superusuário."""
    from sqlmodel import Session, create_engine, select

    from app.core.config import settings
    from app.models.user import UserModel

    headers, user_id = _registrar(client, "AuditSuper")
    completo = _com_academia(client, headers)

    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        usuario = db.exec(select(UserModel).where(UserModel.id == user_id)).one()
        usuario.is_superuser = True
        db.add(usuario)
        db.commit()
    engine.dispose()
    return completo


def _procurar(client: TestClient, headers: dict[str, str], recurso: str, acao: str) -> dict | None:
    resposta = client.get(
        "/api/v1/privacy/audit-logs",
        headers=headers,
        params={"resource_type": recurso, "limit": 200},
    )
    assert resposta.status_code == 200, resposta.text
    for item in _data(resposta)["logs"]:
        if item["action"] == acao:
            return item
    return None


def test_matriz_de_permissoes_reescrita_deixa_registro(client: TestClient, superusuario):
    """Quem pode o quê é a mudança mais crítica que existe na gestão."""
    resposta = client.put(
        "/api/v1/management/permissions/matrix",
        headers=superusuario,
        json={"matrix": {"staff": {"members": ["read"]}}},
    )
    assert resposta.status_code == 200, resposta.text

    registro = _procurar(client, superusuario, "permission_matrix", "update")
    assert registro is not None, "matriz de permissões reescrita sem deixar registro"
    assert registro["actor_user_id"], "o log precisa dizer quem fez"


def test_conceder_e_revogar_permissao_deixam_registro(client: TestClient, superusuario):
    criada = client.post(
        "/api/v1/management/permissions",
        headers=superusuario,
        # `permissions` é catálogo global e já vem semeado; um trio inédito evita
        # colidir com a linha que a seed criou.
        json={"role": "staff", "resource": f"recurso_{uuid.uuid4().hex[:6]}", "action": "read"},
    )
    assert criada.status_code in (200, 201), criada.text
    assert _procurar(client, superusuario, "permission", "create") is not None, "permissão concedida sem registro"

    identificador = _data(criada)["id"]
    apagada = client.delete(f"/api/v1/management/permissions/{identificador}", headers=superusuario)
    assert apagada.status_code in (200, 204), apagada.text

    registro = _procurar(client, superusuario, "permission", "delete")
    assert registro is not None, "permissão revogada sem registro — ninguém saberia quem tirou o acesso"
    assert registro["resource_id"] == identificador


def test_apagar_exercicio_deixa_registro(client: TestClient, dono):
    criado = client.post(
        "/api/v1/management/exercises",
        headers=dono,
        json={"name": f"Exercício {uuid.uuid4().hex[:6]}", "muscle_group_id": "mg_chest"},
    )
    assert criado.status_code in (200, 201), criado.text
    identificador = _data(criado)["id"]

    apagado = client.delete(f"/api/v1/management/exercises/{identificador}", headers=dono)
    assert apagado.status_code in (200, 204), apagado.text

    registro = _procurar(client, dono, "exercise", "delete")
    assert registro is not None, "exercício apagado sem registro"
    assert registro["resource_id"] == identificador, "o log precisa dizer o que foi apagado"


def test_apagar_modelo_de_treino_deixa_registro(client: TestClient, dono):
    criado = client.post(
        "/api/v1/management/workout-templates",
        headers=dono,
        json={"name": f"Modelo {uuid.uuid4().hex[:6]}", "exercises": []},
    )
    assert criado.status_code in (200, 201), criado.text
    identificador = _data(criado)["id"]

    apagado = client.delete(f"/api/v1/management/workout-templates/{identificador}", headers=dono)
    assert apagado.status_code in (200, 204), apagado.text

    registro = _procurar(client, dono, "workout_template", "delete")
    assert registro is not None, "modelo de treino apagado sem registro"
    assert registro["resource_id"] == identificador


def test_configuracao_da_academia_deixa_registro(client: TestClient, dono):
    resposta = client.patch(
        "/api/v1/management/settings",
        headers=dono,
        json={"unit_system": "lbs", "language": "en", "notifications_enabled": False},
    )
    assert resposta.status_code == 200, resposta.text
    assert _procurar(client, dono, "gym_settings", "update") is not None, (
        "configuração que vale para todos os membros mudou sem registro"
    )


def test_marca_da_academia_deixa_registro(client: TestClient, dono):
    resposta = client.patch(
        "/api/v1/management/whitelabel",
        headers=dono,
        json={"app_name": "Marca Nova", "primary_color_hex": "#123456"},
    )
    assert resposta.status_code == 200, resposta.text
    assert _procurar(client, dono, "gym_branding", "update") is not None, (
        "identidade visual do app trocada sem registro"
    )


def test_o_registro_tem_ator_tenant_acao_e_momento(client: TestClient, dono):
    """O requisito lista os campos: ator, tenant, ação, timestamp e payload mínimo."""
    client.patch(
        "/api/v1/management/settings",
        headers=dono,
        json={"unit_system": "kg", "language": "pt", "notifications_enabled": True},
    )
    registro = _procurar(client, dono, "gym_settings", "update")
    assert registro is not None
    for campo in ("id", "actor_user_id", "action", "resource_type", "created_at"):
        assert registro.get(campo), f"o log precisa de `{campo}` — está em branco"

    # O tenant não vem no schema de leitura porque a rota já filtra por academia;
    # o que se prova aqui é que a linha ficou visível no trilho da academia certa
    # e em nenhum outro. A separação por tenant tem cobertura própria.
    outro, _ = _registrar(client, "AuditVizinho")
    vizinho = _com_academia(client, outro)
    assert _procurar(client, vizinho, "gym_settings", "update") is None, (
        "log de auditoria de uma academia apareceu no trilho de outra"
    )
