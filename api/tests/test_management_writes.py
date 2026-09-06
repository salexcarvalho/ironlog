"""IronLog API — Ciclo de vida das escritas de gestão.

Foi em endpoints de escrita que os três defeitos do commit anterior se
esconderam: a varredura de leituras não os alcançava, e um deles estava
duplicado justamente num POST. Aqui cada recurso percorre criar, editar e
remover, que é o caminho que o dashboard exercita.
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


def _register(client: TestClient, prefix: str) -> tuple[dict[str, str], str]:
    email = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"name": prefix, "email": email, "password": "securePassword123!"},
    )
    assert response.status_code in (200, 201), response.text
    payload = _data(response)
    return {"Authorization": f"Bearer {payload['tokens']['access_token']}"}, payload["user"]["id"]


@pytest.fixture(scope="module")
def owner(client: TestClient) -> dict[str, str]:
    headers, _ = _register(client, "WriteOwner")
    gym = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Gym Writes", "slug": f"writes-{uuid.uuid4().hex[:8]}"},
    )
    assert gym.status_code == 200, gym.text
    return {**headers, "X-Gym-Id": _data(gym)["id"]}


@pytest.fixture(scope="module")
def superusuario(client: TestClient) -> dict[str, str]:
    """Escrever no catálogo de permissões é da plataforma, não do tenant.

    `permissions` não tem `gym_id` (SPECS.md §4.3) e vale em toda academia. As
    rotas exigiam apenas ser dono da academia ativa, e criar academia é aberto —
    qualquer um reescrevia a matriz de todos. Agora pede superusuário.
    """
    from sqlmodel import Session, create_engine, select

    from app.core.config import settings
    from app.models.user import UserModel

    headers, user_id = _register(client, "WriteSuper")
    gym = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Gym Super", "slug": f"super-{uuid.uuid4().hex[:8]}"},
    )
    assert gym.status_code == 200, gym.text

    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        usuario = db.exec(select(UserModel).where(UserModel.id == user_id)).one()
        usuario.is_superuser = True
        db.add(usuario)
        db.commit()
    engine.dispose()

    return {**headers, "X-Gym-Id": _data(gym)["id"]}


# ── Grupos musculares e exercícios ──


def test_ciclo_de_grupo_muscular(client: TestClient, owner):
    created = client.post(
        "/api/v1/management/muscle-groups",
        headers=owner,
        json={"name": f"Grupo {uuid.uuid4().hex[:6]}", "color_hex": "#FF6B35"},
    )
    assert created.status_code in (200, 201), created.text
    group_id = _data(created)["id"]

    patched = client.patch(
        f"/api/v1/management/muscle-groups/{group_id}",
        headers=owner,
        json={"name": "Grupo Renomeado"},
    )
    assert patched.status_code == 200, patched.text
    assert _data(patched)["name"] == "Grupo Renomeado"


def test_ciclo_de_exercicio(client: TestClient, owner):
    created = client.post(
        "/api/v1/management/exercises",
        headers=owner,
        json={"name": f"Exercício {uuid.uuid4().hex[:6]}", "muscle_group_id": "mg_chest"},
    )
    assert created.status_code in (200, 201), created.text
    exercise_id = _data(created)["id"]

    patched = client.patch(
        f"/api/v1/management/exercises/{exercise_id}",
        headers=owner,
        json={"name": "Exercício Renomeado", "modality": "functional"},
    )
    assert patched.status_code == 200, patched.text

    override = client.post(
        f"/api/v1/management/exercises/{exercise_id}/override",
        headers=owner,
        json={"name": "Versão da Academia"},
    )
    assert override.status_code < 500, override.text

    removed = client.delete(f"/api/v1/management/exercises/{exercise_id}", headers=owner)
    assert removed.status_code in (200, 204), removed.text


def test_exercicio_inexistente_devolve_404(client: TestClient, owner):
    response = client.patch(
        "/api/v1/management/exercises/ex_nao_existe",
        headers=owner,
        json={"name": "X"},
    )
    assert response.status_code == 404, response.text


# ── Fichas de treino ──


def test_ciclo_de_ficha_de_treino(client: TestClient, owner):
    exercicios = _data(client.get("/api/v1/management/exercises", headers=owner))["items"]
    assert exercicios, "o seed precisa ter exercícios para montar uma ficha"
    exercise_id = exercicios[0]["id"]

    created = client.post(
        "/api/v1/management/workout-templates",
        headers=owner,
        json={
            "name": f"Ficha {uuid.uuid4().hex[:6]}",
            "description": "Criada no teste",
            "exercises": [{"exercise_id": exercise_id, "order_index": 0}],
        },
    )
    assert created.status_code in (200, 201), created.text
    template_id = _data(created)["id"]

    patched = client.patch(
        f"/api/v1/management/workout-templates/{template_id}",
        headers=owner,
        json={"name": "Ficha Renomeada"},
    )
    assert patched.status_code == 200, patched.text

    published = client.post(
        f"/api/v1/management/workout-templates/{template_id}/publish",
        headers=owner,
    )
    assert published.status_code < 500, published.text

    removed = client.delete(f"/api/v1/management/workout-templates/{template_id}", headers=owner)
    assert removed.status_code in (200, 204), removed.text


# ── Gamificação ──


def test_ciclo_de_conquista(client: TestClient, owner):
    created = client.post(
        "/api/v1/management/gamification/achievements",
        headers=owner,
        json={
            "name": f"Conquista {uuid.uuid4().hex[:6]}",
            "description": "Criada no teste",
            "xp_reward": 120,
        },
    )
    assert created.status_code in (200, 201), created.text
    achievement_id = _data(created)["id"]

    patched = client.patch(
        f"/api/v1/management/gamification/achievements/{achievement_id}",
        headers=owner,
        json={"xp_reward": 200, "is_active": False},
    )
    assert patched.status_code == 200, patched.text
    assert _data(patched)["xp_reward"] == 200


def test_atualizacao_de_regras_de_xp(client: TestClient, owner):
    response = client.patch(
        "/api/v1/management/gamification/xp-rules",
        headers=owner,
        json={"rules": [{"rule": "workout_completed", "value": 60}]},
    )
    assert response.status_code == 200, response.text


def test_regra_de_xp_nova_repetida_nao_duplica(client: TestClient, owner):
    """Chave nova enviada duas vezes no mesmo corpo não pode virar duas linhas.

    As regras existentes são carregadas antes do laço, então a segunda
    ocorrência de uma chave *nova* não encontra a primeira — que ainda está
    pendente na sessão — e insere outra. A leitura seguinte passa a devolver a
    mesma regra duas vezes, com valores diferentes.
    """
    chave = f"regra_nova_{uuid.uuid4().hex[:6]}"
    response = client.patch(
        "/api/v1/management/gamification/xp-rules",
        headers=owner,
        json={"rules": [{"rule": chave, "value": 10}, {"rule": chave, "value": 99}]},
    )
    assert response.status_code == 200, response.text

    ocorrencias = [r for r in _data(response) if r["rule"] == chave]
    assert len(ocorrencias) == 1, f"a regra foi duplicada: {ocorrencias}"
    assert ocorrencias[0]["value"] == 99, "vale o último valor enviado"


# ── Configurações e white-label ──


def test_atualizacao_de_settings(client: TestClient, owner):
    response = client.patch(
        "/api/v1/management/settings",
        headers=owner,
        json={"unit_system": "lb", "language": "en", "notifications_enabled": False},
    )
    assert response.status_code == 200, response.text
    assert _data(response)["unit_system"] == "lb"


def test_atualizacao_de_whitelabel(client: TestClient, owner):
    response = client.patch(
        "/api/v1/management/whitelabel",
        headers=owner,
        json={"app_name": "Marca da Academia", "primary_color_hex": "#0C6C76"},
    )
    assert response.status_code == 200, response.text


# ── Permissões ──


def test_ciclo_de_permissao(client: TestClient, superusuario):
    # O recurso era `metrics`, que o seed já cria para `staff`. Passava porque
    # o modelo não declarava a unicidade e o banco de desenvolvimento nasce de
    # `create_all`; contra um banco construído por migration, a restrição
    # existe e a inserção viola. Um nome próprio por execução testa o ciclo sem
    # depender de qual permissão está semeada.
    recurso = f"rec_{uuid.uuid4().hex[:8]}"
    created = client.post(
        "/api/v1/management/permissions",
        headers=superusuario,
        json={"role": "staff", "resource": recurso, "action": "read"},
    )
    assert created.status_code in (200, 201), created.text
    permission_id = _data(created)["id"]

    removed = client.delete(f"/api/v1/management/permissions/{permission_id}", headers=superusuario)
    assert removed.status_code in (200, 204), removed.text


def test_atualizacao_da_matriz_de_permissoes(client: TestClient, superusuario):
    response = client.put(
        "/api/v1/management/permissions/matrix",
        headers=superusuario,
        json={"matrix": {"staff": {"overview": ["read"], "members": ["read"]}}},
    )
    assert response.status_code == 200, response.text


# ── Social ──


def test_preferencias_sociais(client: TestClient, owner):
    response = client.put(
        "/api/v1/social/preferences",
        headers=owner,
        json={"ranking_opt_in": True, "share_opt_in": False},
    )
    assert response.status_code == 200, response.text
    assert _data(response)["ranking_opt_in"] is True


def test_ciclo_de_denuncia_de_conteudo(client: TestClient, owner):
    _, reported_id = _register(client, "Denunciado")

    created = client.post(
        "/api/v1/social/moderation/reports",
        headers=owner,
        json={
            "reported_user_id": reported_id,
            "content_type": "shared_workout",
            "content_id": "sw_teste",
            "reason": "spam",
            "description": "Criada no teste",
        },
    )
    assert created.status_code in (200, 201), created.text
    report_id = _data(created)["id"]

    resolved = client.post(
        f"/api/v1/social/moderation/reports/{report_id}/resolve",
        headers=owner,
        json={"action": "dismissed", "notes": "Sem infração"},
    )
    assert resolved.status_code == 200, resolved.text


# ── Membros ──


def test_atualizacao_de_papel_de_membro(client: TestClient, owner):
    listing = client.get(f"/api/v1/management/gyms/{owner['X-Gym-Id']}/members", headers=owner)
    assert listing.status_code == 200, listing.text
    members = _data(listing)["members"]
    assert members, "o criador da academia é membro dela"

    response = client.patch(
        f"/api/v1/management/gyms/{owner['X-Gym-Id']}/members/{members[0]['id']}",
        headers=owner,
        json={"role": "manager"},
    )
    assert response.status_code < 500, response.text


# ── LGPD ──


@pytest.mark.lgpd
def test_ciclo_de_requisicao_de_privacidade(client: TestClient, owner):
    created = client.post(
        "/api/v1/privacy/requests",
        headers=owner,
        json={"request_type": "portability", "details": "Criada no teste"},
    )
    assert created.status_code in (200, 201), created.text
    request_id = _data(created)["id"]

    processed = client.post(
        f"/api/v1/privacy/requests/{request_id}/process",
        headers=owner,
        json={"action": "completed"},
    )
    assert processed.status_code == 200, processed.text

    export = client.get(f"/api/v1/privacy/requests/{request_id}/export", headers=owner)
    assert export.status_code < 500, export.text
