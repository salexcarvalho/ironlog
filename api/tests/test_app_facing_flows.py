"""IronLog API — Superfície que o app mobile consome.

Social, consultorias, marketplace, indicações, perfil e AI Coach somavam ~430
linhas sem cobertura. É o que o app Flutter chama em produção, e o app acabou
de voltar a compilar — nada aqui estava sendo exercitado de ponta a ponta.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app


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


def _register(client: TestClient, prefix: str) -> tuple[dict[str, str], str]:
    email = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"name": prefix, "email": email, "password": "securePassword123!"},
    )
    assert response.status_code in (200, 201), response.text
    payload = _data(response)
    return {"Authorization": f"Bearer {payload['tokens']['access_token']}"}, payload["user"]["id"]


def _push_session(client: TestClient, headers: dict[str, str]) -> str:
    """Cria uma sessão de treino, que é o objeto que o social compartilha."""
    session_id = f"ws_{uuid.uuid4().hex[:12]}"
    now = datetime.now(UTC).isoformat()
    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "create",
                    "entity": "workout_session",
                    "id": session_id,
                    "local_timestamp": now,
                    "data": {
                        "id": session_id,
                        "name": "Treino",
                        "started_at": now,
                        "duration_minutes": 50,
                        "total_volume_kg": 4200.0,
                        "exercises": [],
                    },
                }
            ],
            "last_sync_at": None,
        },
    )
    assert response.status_code == 200, response.text
    return session_id


# ── Perfil ──


def test_perfil_leitura_e_atualizacao_parcial(client: TestClient):
    headers, user_id = _register(client, "PerfilUser")

    atual = client.get("/api/v1/users/me", headers=headers)
    assert atual.status_code == 200, atual.text
    assert _data(atual)["id"] == user_id

    patched = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"weekly_goal": 6, "body_weight_kg": 82.5},
    )
    assert patched.status_code == 200, patched.text
    perfil = _data(patched)
    assert perfil["weekly_goal"] == 6
    assert perfil["name"], "campo não informado no PATCH não pode ser apagado"


def test_perfil_exige_autenticacao(client: TestClient):
    client.cookies.clear()
    response = client.get("/api/v1/users/me")
    assert response.status_code in (401, 403)
    assert _error(response)["code"] in ("AUTH_REQUIRED", "INVALID_TOKEN")


# ── Social ──


def test_compartilhar_curtir_e_seguir(client: TestClient):
    autor, autor_id = _register(client, "SocialAutor")
    leitor, _ = _register(client, "SocialLeitor")
    session_id = _push_session(client, autor)

    shared = client.post(
        f"/api/v1/social/workouts/{session_id}/share",
        headers=autor,
        json={"caption": "Treino pesado hoje"},
    )
    assert shared.status_code in (200, 201), shared.text

    feed = client.get("/api/v1/social/feed", headers=leitor)
    assert feed.status_code == 200, feed.text

    curtida = client.post(f"/api/v1/social/workouts/{session_id}/like", headers=leitor)
    assert curtida.status_code in (200, 201), curtida.text

    seguir = client.post(f"/api/v1/social/follow/{autor_id}", headers=leitor)
    assert seguir.status_code in (200, 201), seguir.text

    perfil = client.get(f"/api/v1/social/users/{autor_id}", headers=leitor)
    assert perfil.status_code == 200, perfil.text


def test_curtir_duas_vezes_nao_duplica(client: TestClient):
    autor, _ = _register(client, "LikeAutor")
    leitor, _ = _register(client, "LikeLeitor")
    session_id = _push_session(client, autor)
    client.post(f"/api/v1/social/workouts/{session_id}/share", headers=autor, json={"caption": "x"})

    client.post(f"/api/v1/social/workouts/{session_id}/like", headers=leitor)
    segunda = client.post(f"/api/v1/social/workouts/{session_id}/like", headers=leitor)

    assert segunda.status_code < 500, segunda.text
    feed = _data(client.get("/api/v1/social/feed", headers=leitor))
    itens = feed["items"] if isinstance(feed, dict) and "items" in feed else feed
    alvo = [i for i in itens if i.get("workout_session_id") == session_id]
    if alvo:
        assert alvo[0]["likes_count"] <= 1, "curtir duas vezes não pode contar duas"


def test_seguir_a_si_mesmo_e_recusado(client: TestClient):
    headers, user_id = _register(client, "SelfFollow")
    response = client.post(f"/api/v1/social/follow/{user_id}", headers=headers)
    assert response.status_code == 400, response.text


def test_compartilhar_treino_de_outro_usuario_e_recusado(client: TestClient):
    autor, _ = _register(client, "ShareOwner")
    intruso, _ = _register(client, "ShareIntruso")
    session_id = _push_session(client, autor)

    response = client.post(
        f"/api/v1/social/workouts/{session_id}/share",
        headers=intruso,
        json={"caption": "não é meu"},
    )
    assert response.status_code in (403, 404), response.text


# ── Templates da comunidade ──


def test_publicar_listar_e_clonar_template(client: TestClient):
    autor, _ = _register(client, "TplAutor")
    consumidor, _ = _register(client, "TplConsumidor")

    exercicios = _data(client.get("/api/v1/exercises", headers=autor))
    exercise_id = exercicios[0]["id"]

    publicado = client.post(
        "/api/v1/community/templates",
        headers=autor,
        json={
            "name": f"Template {uuid.uuid4().hex[:6]}",
            "description": "Publicado no teste",
            "payload": {"exercises": [{"exercise_id": exercise_id, "order_index": 0}]},
        },
    )
    assert publicado.status_code in (200, 201), publicado.text
    template_id = _data(publicado)["id"]

    listagem = client.get("/api/v1/community/templates", headers=consumidor)
    assert listagem.status_code == 200, listagem.text

    clonado = client.post(f"/api/v1/community/templates/{template_id}/clone", headers=consumidor)
    assert clonado.status_code < 500, clonado.text


# ── Marketplace ──


def test_perfil_profissional_upsert_e_consulta(client: TestClient):
    headers, _ = _register(client, "MktPro")

    criado = client.post(
        "/api/v1/marketplace/professionals/me",
        headers=headers,
        json={
            "display_name": "Treinador Teste",
            "headline": "Força e hipertrofia",
            "bio": "Perfil criado no teste",
            "specialties": ["forca"],
            "service_modes": ["online"],
            "city": "Belo Horizonte",
            "state": "MG",
        },
    )
    assert criado.status_code in (200, 201), criado.text
    professional_id = _data(criado)["id"]

    meu = client.get("/api/v1/marketplace/professionals/me", headers=headers)
    assert meu.status_code == 200, meu.text
    assert _data(meu)["display_name"] == "Treinador Teste"

    detalhe = client.get(f"/api/v1/marketplace/professionals/{professional_id}", headers=headers)
    assert detalhe.status_code == 200, detalhe.text

    listagem = client.get("/api/v1/marketplace/professionals", headers=headers)
    assert listagem.status_code == 200, listagem.text


def test_upsert_do_perfil_profissional_e_idempotente(client: TestClient):
    headers, _ = _register(client, "MktUpsert")
    corpo = {
        "display_name": "Primeiro Nome",
        "specialties": ["forca"],
        "service_modes": ["online"],
    }
    primeiro = client.post("/api/v1/marketplace/professionals/me", headers=headers, json=corpo)
    assert primeiro.status_code in (200, 201), primeiro.text

    corpo["display_name"] = "Nome Atualizado"
    segundo = client.post("/api/v1/marketplace/professionals/me", headers=headers, json=corpo)
    assert segundo.status_code in (200, 201), segundo.text

    assert _data(primeiro)["id"] == _data(segundo)["id"], "upsert não pode criar outro perfil"
    assert _data(segundo)["display_name"] == "Nome Atualizado"


def test_profissional_inexistente_devolve_404(client: TestClient):
    headers, _ = _register(client, "MktMissing")
    response = client.get("/api/v1/marketplace/professionals/pro_nao_existe", headers=headers)
    assert response.status_code == 404, response.text


# ── Consultorias ──


def test_ciclo_de_consultoria_com_chat(client: TestClient):
    profissional, _ = _register(client, "ConsulPro")
    cliente, _ = _register(client, "ConsulCliente")

    perfil = client.post(
        "/api/v1/marketplace/professionals/me",
        headers=profissional,
        json={
            "display_name": "Consultor Teste",
            "specialties": ["forca"],
            "service_modes": ["online"],
        },
    )
    assert perfil.status_code in (200, 201), perfil.text
    professional_profile_id = _data(perfil)["id"]

    contrato = client.post(
        "/api/v1/consultations",
        headers=cliente,
        json={
            "professional_id": professional_profile_id,
            "plan": "mensal",
            "topic": "Ganho de força",
        },
    )
    assert contrato.status_code in (200, 201), contrato.text
    consultation_id = _data(contrato)["id"]

    listagem = client.get("/api/v1/consultations", headers=cliente)
    assert listagem.status_code == 200, listagem.text

    detalhe = client.get(f"/api/v1/consultations/{consultation_id}", headers=cliente)
    assert detalhe.status_code == 200, detalhe.text

    mensagem = client.post(
        f"/api/v1/consultations/{consultation_id}/messages",
        headers=cliente,
        json={"content": "Olá, quero começar."},
    )
    assert mensagem.status_code in (200, 201), mensagem.text

    historico = client.get(f"/api/v1/consultations/{consultation_id}/messages", headers=profissional)
    assert historico.status_code == 200, historico.text
    itens = _data(historico)
    itens = itens["items"] if isinstance(itens, dict) and "items" in itens else itens
    assert itens, "a mensagem enviada tem de aparecer para o outro lado"

    chamada = client.post(f"/api/v1/consultations/{consultation_id}/video-call", headers=profissional)
    assert chamada.status_code < 500, chamada.text

    painel = client.get("/api/v1/professional/dashboard", headers=profissional)
    assert painel.status_code == 200, painel.text


def test_consultoria_alheia_nao_e_acessivel(client: TestClient):
    profissional, _ = _register(client, "ConsulOwner")
    cliente, _ = _register(client, "ConsulClient2")
    intruso, _ = _register(client, "ConsulIntruso")

    perfil = client.post(
        "/api/v1/marketplace/professionals/me",
        headers=profissional,
        json={"display_name": "Dono", "specialties": ["forca"], "service_modes": ["online"]},
    )
    contrato = client.post(
        "/api/v1/consultations",
        headers=cliente,
        json={"professional_id": _data(perfil)["id"], "plan": "mensal"},
    )
    consultation_id = _data(contrato)["id"]

    response = client.get(f"/api/v1/consultations/{consultation_id}", headers=intruso)
    assert response.status_code in (403, 404), "consultoria é conversa privada entre cliente e profissional"


# ── Indicações ──


def test_codigo_de_indicacao_e_resgate(client: TestClient):
    indicador, _ = _register(client, "RefOwner")
    indicado, _ = _register(client, "RefFriend")

    meu = client.get("/api/v1/referrals/me", headers=indicador)
    assert meu.status_code == 200, meu.text
    codigo = _data(meu)["referral_code"]
    assert codigo, "todo usuário precisa de um código"

    resgate = client.post("/api/v1/referrals/redeem", headers=indicado, json={"code": codigo})
    assert resgate.status_code in (200, 201), resgate.text

    depois = client.get("/api/v1/referrals/me", headers=indicador)
    assert _data(depois)["completed_referrals"] >= 1


def test_resgatar_o_proprio_codigo_e_recusado(client: TestClient):
    headers, _ = _register(client, "RefSelf")
    codigo = _data(client.get("/api/v1/referrals/me", headers=headers))["referral_code"]

    response = client.post("/api/v1/referrals/redeem", headers=headers, json={"code": codigo})
    assert response.status_code == 400, response.text


def test_codigo_inexistente_e_recusado(client: TestClient):
    headers, _ = _register(client, "RefBad")
    response = client.post("/api/v1/referrals/redeem", headers=headers, json={"code": "NAOEXISTE"})
    assert response.status_code in (400, 404), response.text


# ── AI Coach ──


def test_config_de_providers_de_ia(client: TestClient):
    headers, _ = _register(client, "AiConfig")
    response = client.get("/api/v1/ai/providers/config", headers=headers)
    assert response.status_code == 200, response.text


def test_plano_de_treino_por_ia_exige_premium(client: TestClient):
    """Geração de plano é recurso pago.

    O app já tratava assim (`PremiumFeatureCodes.aiWorkoutPlan`) e o endpoint
    irmão `/analytics/plateau-detection` também exige premium, mas este usava
    só `get_current_user`: quem chamasse a API direto gerava plano de graça,
    queimando tokens de LLM pagos.
    """
    headers, _ = _register(client, "AiFree")
    response = client.post(
        "/api/v1/ai/workout-plan/generate",
        headers=headers,
        json={"objective": "hipertrofia", "days_per_week": 4, "level": "intermediate"},
    )

    assert response.status_code == 402, response.text
    assert _error(response)["code"] == "PREMIUM_REQUIRED"


def test_plano_de_treino_por_ia_passa_do_gate_com_assinatura(client: TestClient):
    """Com premium ativo o guard libera — a falha seguinte é de configuração.

    Sem chave de LLM no ambiente a geração não conclui, e é justamente por
    chegar lá que se prova que o gate deixou passar.
    """
    from datetime import timedelta

    headers, user_id = _register(client, "AiPremium")
    expires_at_ms = int((datetime.now(UTC) + timedelta(days=30)).timestamp() * 1000)
    webhook = client.post(
        "/api/v1/premium/webhook/revenuecat",
        json={
            "event": {
                "type": "INITIAL_PURCHASE",
                "app_user_id": user_id,
                "product_id": "ironlog_premium_monthly",
                "expiration_at_ms": expires_at_ms,
            }
        },
    )
    assert webhook.status_code == 200, webhook.text

    response = client.post(
        "/api/v1/ai/workout-plan/generate",
        headers=headers,
        json={"objective": "hipertrofia", "days_per_week": 4, "level": "intermediate"},
    )
    assert response.status_code != 402, "assinante não pode ser barrado pelo gate"
