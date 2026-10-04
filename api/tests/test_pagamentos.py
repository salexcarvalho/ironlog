"""IronLog API — Pagamentos (`API_PLAN.md` §8.5).

As três rotas de §8.5. Nenhuma existia: o motivo registrado no inventário era a
escolha do provedor, porque `POST /payments/webhook` não se escreve sem saber o
formato e a assinatura de quem chama.

O grosso destes testes é sobre o webhook, e não por acaso: é a única rota da API
que um estranho pode chamar e que mexe em dinheiro. As garantias travadas aqui:

- sem cabeçalho de origem, 401 — antes de o corpo virar JSON;
- token do Asaas errado, 401; certo, aceita;
- assinatura do Stripe errada, 401; fora da janela de tempo, 401 também, mesmo
  sendo uma assinatura que já foi válida;
- webhook não configurado recusa em vez de aceitar;
- reentrega do mesmo evento não duplica nem reescreve `paid_at`;
- cobrança de outra pessoa não aparece na listagem.

E uma que não é do webhook: **cobrança só vira "paid" pelo webhook**. O checkout
diz que a cobrança foi criada, não que o dinheiro chegou.

Marcadores `contract` e `tenant`.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine, select

from app.core.config import settings
from app.main import app
from app.models.payment import InvoiceModel
from app.services import payments as provedores

pytestmark = pytest.mark.contract

SEGREDO_STRIPE = "whsec_teste_" + "a" * 24
TOKEN_ASAAS = "token-de-teste-com-mais-de-32-caracteres-ok"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(resposta):
    corpo = resposta.json()
    return corpo["data"] if isinstance(corpo, dict) and "data" in corpo else corpo


def _registrar(client: TestClient, nome: str) -> dict[str, str]:
    email = f"{nome.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": nome, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return {"Authorization": f"Bearer {_data(resposta)['tokens']['access_token']}"}


@pytest.fixture
def segredos(monkeypatch: pytest.MonkeyPatch):
    """Credenciais de webhook configuradas, como em produção."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", SEGREDO_STRIPE)
    monkeypatch.setattr(settings, "asaas_webhook_token", TOKEN_ASAAS)


def _gravar_cobranca(user_id: str, provedor: str, id_no_provedor: str, status: str = "pending") -> str:
    engine = create_engine(settings.database_url_sync)
    invoice_id = f"inv_{uuid.uuid4().hex[:12]}"
    with Session(engine) as db:
        db.add(
            InvoiceModel(
                id=invoice_id,
                user_id=user_id,
                provider=provedor,
                provider_payment_id=id_no_provedor,
                method="pix" if provedor == "asaas" else "card",
                amount_cents=4990,
                currency="BRL",
                status=status,
                description="Assinatura mensal",
            )
        )
        db.commit()
    return invoice_id


def _ler_cobranca(invoice_id: str) -> InvoiceModel:
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        linha = db.exec(select(InvoiceModel).where(InvoiceModel.id == invoice_id)).one()
        db.expunge(linha)
        return linha


def _id_do_usuario(client: TestClient, headers: dict[str, str]) -> str:
    return _data(client.get("/api/v1/users/me", headers=headers))["id"]


def _assinatura_stripe(corpo: bytes, quando: int | None = None) -> str:
    quando = int(time.time()) if quando is None else quando
    mac = hmac.new(SEGREDO_STRIPE.encode(), f"{quando}.".encode() + corpo, hashlib.sha256)
    return f"t={quando},v1={mac.hexdigest()}"


# ── Roteamento por método ──


@pytest.mark.parametrize(("metodo", "provedor"), [("pix", "asaas"), ("boleto", "asaas"), ("card", "stripe")])
def test_o_metodo_decide_o_provedor(metodo, provedor):
    """O cliente pede como pagar; a plataforma escolhe o gateway."""
    assert provedores.provedor_para(metodo) == provedor


def test_metodo_desconhecido_e_recusado(client: TestClient):
    headers = _registrar(client, "PagMetodo")
    resposta = client.post(
        "/api/v1/payments/checkout-session",
        headers=headers,
        json={"method": "cheque", "amount_cents": 4990, "description": "Assinatura"},
    )
    assert resposta.status_code == 422, resposta.text


def test_sem_credencial_o_checkout_recusa_com_503(client: TestClient, monkeypatch):
    """503 e não 500: é dependência ausente, não defeito do servidor."""
    monkeypatch.setattr(settings, "asaas_api_key", None)
    headers = _registrar(client, "PagSemCred")

    resposta = client.post(
        "/api/v1/payments/checkout-session",
        headers=headers,
        json={"method": "pix", "amount_cents": 4990, "description": "Assinatura mensal"},
    )
    assert resposta.status_code == 503, resposta.text
    assert "não configurada" in resposta.text or "nao configurada" in resposta.text


# ── Webhook: origem ──


def test_sem_cabecalho_de_origem_e_recusado(client: TestClient, segredos):
    resposta = client.post("/api/v1/payments/webhook", json={"event": "PAYMENT_RECEIVED"})
    assert resposta.status_code == 401, resposta.text


def test_token_do_asaas_errado_e_recusado(client: TestClient, segredos):
    resposta = client.post(
        "/api/v1/payments/webhook",
        headers={"asaas-access-token": "token-errado"},
        json={"event": "PAYMENT_RECEIVED", "payment": {"id": "pay_x"}},
    )
    assert resposta.status_code == 401, resposta.text


def test_assinatura_do_stripe_errada_e_recusada(client: TestClient, segredos):
    corpo = json.dumps({"type": "checkout.session.completed"}).encode()
    resposta = client.post(
        "/api/v1/payments/webhook",
        headers={"Stripe-Signature": f"t={int(time.time())},v1={'0' * 64}"},
        content=corpo,
    )
    assert resposta.status_code == 401, resposta.text


def test_assinatura_valida_mas_velha_e_recusada(client: TestClient, segredos):
    """Requisição capturada não pode ser reenviada depois.

    A assinatura continua conferindo — o corpo não mudou. O que a invalida é o
    `t`, que entra no HMAC justamente para isso.
    """
    corpo = json.dumps({"type": "checkout.session.completed", "data": {"object": {"id": "cs_x"}}}).encode()
    ha_uma_hora = int(time.time()) - 3600

    resposta = client.post(
        "/api/v1/payments/webhook",
        headers={"Stripe-Signature": _assinatura_stripe(corpo, ha_uma_hora)},
        content=corpo,
    )
    assert resposta.status_code == 401, resposta.text


def test_webhook_nao_configurado_recusa_em_vez_de_aceitar(client: TestClient, monkeypatch):
    """Aceitar sem segredo deixaria qualquer POST marcar cobrança como paga."""
    monkeypatch.setattr(settings, "asaas_webhook_token", None)
    monkeypatch.setattr(settings, "stripe_webhook_secret", None)

    resposta = client.post(
        "/api/v1/payments/webhook",
        headers={"asaas-access-token": "qualquer-coisa"},
        json={"event": "PAYMENT_RECEIVED", "payment": {"id": "pay_x"}},
    )
    assert resposta.status_code == 401, resposta.text


def test_corpo_invalido_e_400_e_nao_500(client: TestClient, segredos):
    resposta = client.post(
        "/api/v1/payments/webhook",
        headers={"asaas-access-token": TOKEN_ASAAS},
        content=b"nao sou json",
    )
    assert resposta.status_code == 400, resposta.text


# ── Webhook: efeito ──


def test_pagamento_recebido_no_asaas_marca_como_paga(client: TestClient, segredos):
    headers = _registrar(client, "PagAsaas")
    id_no_provedor = f"pay_{uuid.uuid4().hex[:12]}"
    invoice_id = _gravar_cobranca(_id_do_usuario(client, headers), "asaas", id_no_provedor)

    resposta = client.post(
        "/api/v1/payments/webhook",
        headers={"asaas-access-token": TOKEN_ASAAS},
        json={"event": "PAYMENT_RECEIVED", "payment": {"id": id_no_provedor}},
    )
    assert resposta.status_code == 200, resposta.text

    linha = _ler_cobranca(invoice_id)
    assert linha.status == "paid"
    assert linha.paid_at is not None


def test_checkout_completo_no_stripe_marca_como_paga(client: TestClient, segredos):
    headers = _registrar(client, "PagStripe")
    id_no_provedor = f"cs_{uuid.uuid4().hex[:12]}"
    invoice_id = _gravar_cobranca(_id_do_usuario(client, headers), "stripe", id_no_provedor)

    corpo = json.dumps({"type": "checkout.session.completed", "data": {"object": {"id": id_no_provedor}}}).encode()
    resposta = client.post(
        "/api/v1/payments/webhook",
        headers={"Stripe-Signature": _assinatura_stripe(corpo)},
        content=corpo,
    )
    assert resposta.status_code == 200, resposta.text
    assert _ler_cobranca(invoice_id).status == "paid"


def test_reentrega_do_mesmo_evento_nao_reescreve_o_pagamento(client: TestClient, segredos):
    """O provedor reenvia quando não recebe 200. Duas vezes não é duas coisas."""
    headers = _registrar(client, "PagReentrega")
    id_no_provedor = f"pay_{uuid.uuid4().hex[:12]}"
    invoice_id = _gravar_cobranca(_id_do_usuario(client, headers), "asaas", id_no_provedor)

    corpo = {"event": "PAYMENT_RECEIVED", "payment": {"id": id_no_provedor}}
    cabecalho = {"asaas-access-token": TOKEN_ASAAS}

    primeira = client.post("/api/v1/payments/webhook", headers=cabecalho, json=corpo)
    pago_em = _ler_cobranca(invoice_id).paid_at
    segunda = client.post("/api/v1/payments/webhook", headers=cabecalho, json=corpo)

    assert _data(primeira)["updated"] is True
    assert _data(segunda)["updated"] is False, "a reentrega mexeu na cobrança de novo"
    assert _ler_cobranca(invoice_id).paid_at == pago_em


def test_evento_que_nao_acompanhamos_responde_200(client: TestClient, segredos):
    """Recusar faria o provedor reentregar em laço, para sempre."""
    resposta = client.post(
        "/api/v1/payments/webhook",
        headers={"asaas-access-token": TOKEN_ASAAS},
        json={"event": "PAYMENT_BANK_SLIP_VIEWED", "payment": {"id": "pay_qualquer"}},
    )
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["updated"] is False


def test_cobranca_desconhecida_responde_200_sem_criar_nada(client: TestClient, segredos):
    """Reentregar não faria a cobrança aparecer."""
    resposta = client.post(
        "/api/v1/payments/webhook",
        headers={"asaas-access-token": TOKEN_ASAAS},
        json={"event": "PAYMENT_RECEIVED", "payment": {"id": f"pay_{uuid.uuid4().hex}"}},
    )
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["updated"] is False


def test_pagamento_atrasado_marca_como_falha(client: TestClient, segredos):
    headers = _registrar(client, "PagAtrasado")
    id_no_provedor = f"pay_{uuid.uuid4().hex[:12]}"
    invoice_id = _gravar_cobranca(_id_do_usuario(client, headers), "asaas", id_no_provedor)

    client.post(
        "/api/v1/payments/webhook",
        headers={"asaas-access-token": TOKEN_ASAAS},
        json={"event": "PAYMENT_OVERDUE", "payment": {"id": id_no_provedor}},
    )
    linha = _ler_cobranca(invoice_id)
    assert linha.status == "failed"
    assert linha.paid_at is None


def test_cobranca_criada_nao_marca_como_paga():
    """`PAYMENT_CREATED` é cobrança emitida, não dinheiro recebido."""
    identificador, novo_status = provedores.ler_evento(
        "asaas", {"event": "PAYMENT_CREATED", "payment": {"id": "pay_x"}}
    )
    assert identificador == "pay_x"
    assert novo_status is None


# ── Listagem ──


@pytest.mark.tenant
def test_a_listagem_so_traz_as_cobrancas_de_quem_pediu(client: TestClient):
    dono = _registrar(client, "PagDono")
    outro = _registrar(client, "PagOutro")

    meu = _gravar_cobranca(_id_do_usuario(client, dono), "asaas", f"pay_{uuid.uuid4().hex[:12]}")
    alheio = _gravar_cobranca(_id_do_usuario(client, outro), "asaas", f"pay_{uuid.uuid4().hex[:12]}")

    ids = {c["id"] for c in _data(client.get("/api/v1/payments/invoices", headers=dono))}
    assert meu in ids
    assert alheio not in ids


def test_a_listagem_filtra_por_status(client: TestClient):
    headers = _registrar(client, "PagFiltro")
    user_id = _id_do_usuario(client, headers)
    pendente = _gravar_cobranca(user_id, "asaas", f"pay_{uuid.uuid4().hex[:12]}", status="pending")
    paga = _gravar_cobranca(user_id, "asaas", f"pay_{uuid.uuid4().hex[:12]}", status="paid")

    ids = {c["id"] for c in _data(client.get("/api/v1/payments/invoices?status=paid", headers=headers))}
    assert paga in ids
    assert pendente not in ids


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [
        ("post", "/api/v1/payments/checkout-session"),
        ("get", "/api/v1/payments/invoices"),
    ],
)
def test_as_rotas_de_usuario_exigem_credencial(metodo, caminho):
    """O webhook fica de fora: quem chama é o provedor, não um usuário."""
    with TestClient(app) as anonimo:
        kwargs = {"json": {}} if metodo == "post" else {}
        resposta = getattr(anonimo, metodo)(caminho, **kwargs)
    assert resposta.status_code in (401, 403), f"{metodo.upper()} {caminho} -> {resposta.status_code}"
