"""IronLog API — Webhook do RevenueCat.

Este endpoint liga e desliga o premium de qualquer conta a partir de um POST sem
sessão. A única coisa que o autentica é a assinatura HMAC — e a verificação
estava dentro de `if settings.revenuecat_webhook_secret:`, cujo default é
`None`. Nada no projeto exigia a variável: nem o guard de produção, nem o
`docker-compose.production.yml`.

Ou seja, sem configurar, o endpoint não tinha autenticação nenhuma. O ataque é
um `curl`:

    POST /api/v1/premium/webhook/revenuecat
    {"event": {"type": "INITIAL_PURCHASE",
               "app_user_id": "<id de qualquer usuário>",
               "expiration_at_ms": 4102444800000}}

Premium vitalício, para a conta que o atacante escolher, de graça. Foi
reproduzido antes da correção.

A função tinha 90% das linhas cobertas apenas porque o caminho feliz passa por
ela; nenhum teste no repositório mencionava o webhook ou o segredo.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.core.config import settings
from app.main import app

pytestmark = pytest.mark.contract

ROTA = "/api/v1/premium/webhook/revenuecat"
SEGREDO = "segredo-do-webhook-revenuecat"
EXPIRACAO_DISTANTE = 4102444800000  # 2100-01-01


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


@pytest.fixture
def usuario(client: TestClient) -> dict:
    email = f"premium-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": "Alvo", "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    dados = _data(resposta)
    return {
        "id": dados["user"]["id"],
        "headers": {"Authorization": f"Bearer {dados['tokens']['access_token']}"},
    }


def _status_premium(client: TestClient, usuario: dict) -> dict:
    resposta = client.get("/api/v1/premium/status", headers=usuario["headers"])
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)


def _evento(user_id: str, tipo: str = "INITIAL_PURCHASE", **extra) -> bytes:
    evento = {"type": tipo, "app_user_id": user_id, "expiration_at_ms": EXPIRACAO_DISTANTE}
    evento.update(extra)
    return json.dumps({"event": evento}).encode("utf-8")


def _assinar(corpo: bytes, segredo: str = SEGREDO) -> str:
    return hmac.new(segredo.encode("utf-8"), corpo, hashlib.sha256).hexdigest()


@pytest.fixture
def configurado(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "revenuecat_webhook_secret", SEGREDO)


# ── O buraco ──


def test_sem_segredo_configurado_producao_recusa(client: TestClient, usuario, monkeypatch):
    """Era o buraco: sem segredo, o POST anônimo passava e dava premium."""
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "revenuecat_webhook_secret", None)

    resposta = client.post(ROTA, content=_evento(usuario["id"]))
    assert resposta.status_code == 500, resposta.text
    assert _status_premium(client, usuario)["is_premium"] is False


@pytest.mark.parametrize("ambiente", ["staging", "homolog", "preview", "qa", "production"])
def test_nenhum_ambiente_alem_do_local_aceita_webhook_sem_segredo(
    client: TestClient, usuario, monkeypatch, ambiente: str
):
    monkeypatch.setattr(settings, "app_env", ambiente)
    monkeypatch.setattr(settings, "revenuecat_webhook_secret", None)

    assert client.post(ROTA, content=_evento(usuario["id"])).status_code == 500
    assert _status_premium(client, usuario)["is_premium"] is False


def test_desenvolvimento_local_continua_aceitando_sem_segredo(client: TestClient, usuario, monkeypatch):
    """Testar o fluxo de premium sem conta no RevenueCat precisa continuar possível."""
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "revenuecat_webhook_secret", None)

    assert client.post(ROTA, content=_evento(usuario["id"])).status_code == 200
    assert _status_premium(client, usuario)["is_premium"] is True


def test_assinatura_ausente_e_recusada(client: TestClient, usuario, configurado):
    resposta = client.post(ROTA, content=_evento(usuario["id"]))
    assert resposta.status_code == 401
    assert _status_premium(client, usuario)["is_premium"] is False


def test_assinatura_errada_e_recusada(client: TestClient, usuario, configurado):
    corpo = _evento(usuario["id"])
    resposta = client.post(ROTA, content=corpo, headers={"X-RevenueCat-Signature": _assinar(corpo, "outro-segredo")})
    assert resposta.status_code == 401
    assert _status_premium(client, usuario)["is_premium"] is False


def test_assinatura_de_outro_corpo_nao_serve(client: TestClient, usuario, configurado):
    """Replay com o corpo trocado: a assinatura cobre o corpo inteiro."""
    assinatura = _assinar(_evento(usuario["id"], tipo="EXPIRATION"))
    resposta = client.post(
        ROTA,
        content=_evento(usuario["id"], tipo="INITIAL_PURCHASE"),
        headers={"X-RevenueCat-Signature": assinatura},
    )
    assert resposta.status_code == 401
    assert _status_premium(client, usuario)["is_premium"] is False


# ── Caminho legítimo ──


def _enviar_assinado(client: TestClient, corpo: bytes):
    return client.post(ROTA, content=corpo, headers={"X-RevenueCat-Signature": _assinar(corpo)})


def test_compra_assinada_liga_o_premium(client: TestClient, usuario, configurado):
    assert _enviar_assinado(client, _evento(usuario["id"])).status_code == 200
    estado = _status_premium(client, usuario)
    assert estado["is_premium"] is True
    assert estado["premium_expires_at"].startswith("2100")


@pytest.mark.parametrize(
    "tipo",
    ["INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION", "NON_RENEWING_PURCHASE", "PRODUCT_CHANGE"],
)
def test_eventos_que_ligam_o_premium(client: TestClient, usuario, configurado, tipo: str):
    assert _enviar_assinado(client, _evento(usuario["id"], tipo=tipo)).status_code == 200
    assert _status_premium(client, usuario)["is_premium"] is True


def test_expiracao_desliga_o_premium(client: TestClient, usuario, configurado):
    _enviar_assinado(client, _evento(usuario["id"]))
    assert _status_premium(client, usuario)["is_premium"] is True

    assert _enviar_assinado(client, _evento(usuario["id"], tipo="EXPIRATION")).status_code == 200
    assert _status_premium(client, usuario)["is_premium"] is False


def test_cancelamento_mantem_acesso_ate_a_data(client: TestClient, usuario, configurado):
    """Cancelar não é expirar: o acesso vale até a data já paga."""
    _enviar_assinado(client, _evento(usuario["id"]))
    assert _enviar_assinado(client, _evento(usuario["id"], tipo="CANCELLATION")).status_code == 200
    assert _status_premium(client, usuario)["is_premium"] is True


def test_cancelamento_com_data_no_passado_desliga(client: TestClient, usuario, configurado):
    corpo = _evento(usuario["id"], tipo="CANCELLATION", expiration_at_ms=1000)
    assert _enviar_assinado(client, corpo).status_code == 200
    assert _status_premium(client, usuario)["is_premium"] is False


def test_evento_sem_user_id_e_ignorado(client: TestClient, configurado):
    corpo = json.dumps({"event": {"type": "INITIAL_PURCHASE"}}).encode("utf-8")
    resposta = _enviar_assinado(client, corpo)
    assert resposta.status_code == 200
    assert "without user id" in resposta.json()["message"]


def test_evento_para_usuario_inexistente_e_ignorado(client: TestClient, configurado):
    corpo = _evento("usr_naoexiste")
    resposta = _enviar_assinado(client, corpo)
    assert resposta.status_code == 200
    assert "unknown user" in resposta.json()["message"]


@pytest.mark.parametrize("corpo", [b"{nao e json", b'"apenas uma string"', b"[1, 2, 3]"])
def test_corpo_invalido_da_400_e_nao_500(client: TestClient, configurado, corpo: bytes):
    """Corpo malformado é erro de quem chamou; virava 500 por json.loads solto."""
    assert _enviar_assinado(client, corpo).status_code == 400
