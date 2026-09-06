"""IronLog API — Contratação de consultoria (`API_PLAN.md` §8.1).

`POST /professionals/:id/contract` era a última rota do inventário que não
dependia de um provedor de IA. O motivo registrado era concreto: faltava a
tabela de contrato e faltava a cobrança para amarrar nela.

O que estes testes travam:

- **o contrato nasce `pending_payment`.** O exemplo da spec mostra
  `status: "active"` já na resposta. Responder isso entregaria a consultoria a
  quem apenas abriu a tela de pagamento;
- **quem ativa é o webhook**, no mesmo ponto em que a fatura vira `paid`. Sem
  esse elo o cliente pagaria e continuaria sem acesso;
- **o preço sai do perfil do profissional**, não de uma tabela fixa no código;
- **contrato vigente bloqueia um segundo** — dois toques no botão seriam duas
  cobranças.

Marcador `contract`.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine, select

from app.core.config import settings
from app.main import app
from app.models.marketplace import ProfessionalContractModel
from app.models.payment import InvoiceModel
from app.services import payments as provedores

pytestmark = pytest.mark.contract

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


def _criar_perfil(
    client: TestClient,
    headers: dict[str, str],
    *,
    preco: float | None = 149.90,
    ativo: bool = True,
) -> str:
    resposta = client.post(
        "/api/v1/marketplace/professionals/me",
        headers=headers,
        json={
            "display_name": "Treinador Teste",
            "session_price_brl": preco,
            "is_active": ativo,
        },
    )
    assert resposta.status_code in (200, 201), resposta.text
    return _data(resposta)["id"]


@pytest.fixture
def provedor_disponivel(monkeypatch: pytest.MonkeyPatch):
    """Provedor de pagamento respondendo, com id previsível por cobrança."""
    criadas: list[str] = []

    async def _fake(**kwargs):
        id_no_provedor = f"pay_{uuid.uuid4().hex[:10]}"
        criadas.append(id_no_provedor)
        return "asaas", provedores.CobrancaCriada(
            provider_payment_id=id_no_provedor,
            checkout_url=f"https://pagar.exemplo/{id_no_provedor}",
        )

    monkeypatch.setattr(provedores, "criar_cobranca", _fake)
    monkeypatch.setattr(settings, "asaas_webhook_token", TOKEN_ASAAS)
    return criadas


def _contrato(contract_id: str) -> ProfessionalContractModel:
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        linha = db.exec(select(ProfessionalContractModel).where(ProfessionalContractModel.id == contract_id)).one()
        db.expunge(linha)
        return linha


def _fatura(invoice_id: str) -> InvoiceModel:
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        linha = db.exec(select(InvoiceModel).where(InvoiceModel.id == invoice_id)).one()
        db.expunge(linha)
        return linha


def _contratar(client: TestClient, headers, perfil_id: str, plano: str = "monthly_consultation"):
    return client.post(
        f"/api/v1/marketplace/professionals/{perfil_id}/contract",
        headers=headers,
        json={"plan": plano, "method": "pix"},
    )


# ── Contratação ──


def test_contratacao_cria_contrato_pendente_e_cobranca(client: TestClient, provedor_disponivel):
    prof = _registrar(client, "ProfContrato")
    perfil_id = _criar_perfil(client, prof, preco=149.90)
    cliente = _registrar(client, "CliContrato")

    resposta = _contratar(client, cliente, perfil_id)
    assert resposta.status_code == 201, resposta.text
    corpo = _data(resposta)

    assert corpo["status"] == "pending_payment", "nascer 'active' entregaria a consultoria sem pagamento"
    assert corpo["sessions_included"] == 4
    assert corpo["amount_cents"] == 14990 * 4, "preço vem do perfil, multiplicado pelas sessões do plano"
    assert corpo["checkout_url"], "sem URL de checkout o cliente não tem como pagar"
    assert corpo["ends_at"] > corpo["starts_at"]

    assert _fatura(corpo["invoice_id"]).status == "pending"
    assert _contrato(corpo["contract_id"]).invoice_id == corpo["invoice_id"]


@pytest.mark.parametrize(
    ("plano", "sessoes"),
    [("single_session", 1), ("monthly_consultation", 4), ("quarterly_consultation", 12)],
)
def test_cada_plano_tem_suas_sessoes(client: TestClient, provedor_disponivel, plano, sessoes):
    prof = _registrar(client, "ProfPlano")
    perfil_id = _criar_perfil(client, prof, preco=100.0)
    cliente = _registrar(client, "CliPlano")

    corpo = _data(_contratar(client, cliente, perfil_id, plano=plano))
    assert corpo["sessions_included"] == sessoes
    assert corpo["amount_cents"] == 10000 * sessoes


def test_plano_desconhecido_e_recusado(client: TestClient, provedor_disponivel):
    prof = _registrar(client, "ProfPlanoRuim")
    perfil_id = _criar_perfil(client, prof)
    cliente = _registrar(client, "CliPlanoRuim")

    assert _contratar(client, cliente, perfil_id, plano="vitalicio").status_code == 422


def test_nao_da_para_contratar_a_si_mesmo(client: TestClient, provedor_disponivel):
    prof = _registrar(client, "ProfEuMesmo")
    perfil_id = _criar_perfil(client, prof)

    assert _contratar(client, prof, perfil_id).status_code == 422


def test_profissional_sem_preco_nao_pode_ser_contratado(client: TestClient, provedor_disponivel):
    """Arbitrar um preço pela plataforma seria inventar o preço de outra pessoa."""
    prof = _registrar(client, "ProfSemPreco")
    perfil_id = _criar_perfil(client, prof, preco=None)
    cliente = _registrar(client, "CliSemPreco")

    resposta = _contratar(client, cliente, perfil_id)
    assert resposta.status_code == 422, resposta.text
    assert "preço" in resposta.text or "preco" in resposta.text


def test_profissional_inativo_nao_pode_ser_contratado(client: TestClient, provedor_disponivel):
    prof = _registrar(client, "ProfInativo")
    perfil_id = _criar_perfil(client, prof, ativo=False)
    cliente = _registrar(client, "CliInativo")

    assert _contratar(client, cliente, perfil_id).status_code == 422


def test_contrato_vigente_bloqueia_um_segundo(client: TestClient, provedor_disponivel):
    """Dois toques no botão não podem virar duas cobranças."""
    prof = _registrar(client, "ProfDuplo")
    perfil_id = _criar_perfil(client, prof)
    cliente = _registrar(client, "CliDuplo")

    assert _contratar(client, cliente, perfil_id).status_code == 201
    segunda = _contratar(client, cliente, perfil_id)
    assert segunda.status_code == 409, segunda.text


def test_profissional_inexistente_da_404(client: TestClient, provedor_disponivel):
    cliente = _registrar(client, "CliInexistente")
    assert _contratar(client, cliente, "pro_naoexiste").status_code == 404


def test_contratar_exige_autenticacao(client: TestClient):
    resposta = client.post(
        "/api/v1/marketplace/professionals/pro_qualquer/contract",
        json={"plan": "monthly_consultation"},
    )
    assert resposta.status_code in (401, 403)


def test_provedor_fora_do_ar_devolve_503_e_nao_deixa_contrato_pendurado(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    prof = _registrar(client, "ProfForaDoAr")
    perfil_id = _criar_perfil(client, prof)
    cliente = _registrar(client, "CliForaDoAr")

    async def _falha(**kwargs):
        raise provedores.PagamentoIndisponivelError("Provedor fora do ar.")

    monkeypatch.setattr(provedores, "criar_cobranca", _falha)

    resposta = _contratar(client, cliente, perfil_id)
    assert resposta.status_code == 503, resposta.text

    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        pendurados = db.exec(
            select(ProfessionalContractModel).where(ProfessionalContractModel.professional_profile_id == perfil_id)
        ).all()
    assert pendurados == [], "contrato sem cobrança não pode sobrar no banco"


# ── Ativação pelo pagamento ──


def _webhook_asaas(client: TestClient, id_no_provedor: str, evento: str):
    return client.post(
        "/api/v1/payments/webhook",
        headers={"asaas-access-token": TOKEN_ASAAS},
        json={"event": evento, "payment": {"id": id_no_provedor}},
    )


def test_pagamento_confirmado_ativa_o_contrato(client: TestClient, provedor_disponivel):
    prof = _registrar(client, "ProfAtiva")
    perfil_id = _criar_perfil(client, prof)
    cliente = _registrar(client, "CliAtiva")

    corpo = _data(_contratar(client, cliente, perfil_id))
    assert _contrato(corpo["contract_id"]).status == "pending_payment"

    resposta = _webhook_asaas(client, provedor_disponivel[-1], "PAYMENT_RECEIVED")
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["updated"] is True

    assert _contrato(corpo["contract_id"]).status == "active", "pagou e continuou sem acesso"
    assert _fatura(corpo["invoice_id"]).status == "paid"


def test_pagamento_falho_cancela_o_contrato_pendente(client: TestClient, provedor_disponivel):
    prof = _registrar(client, "ProfCancela")
    perfil_id = _criar_perfil(client, prof)
    cliente = _registrar(client, "CliCancela")

    corpo = _data(_contratar(client, cliente, perfil_id))
    _webhook_asaas(client, provedor_disponivel[-1], "PAYMENT_OVERDUE")

    assert _contrato(corpo["contract_id"]).status == "canceled"


def test_contrato_cancelado_libera_nova_contratacao(client: TestClient, provedor_disponivel):
    """O bloqueio é do contrato vigente; um que caiu não pode prender o cliente."""
    prof = _registrar(client, "ProfLibera")
    perfil_id = _criar_perfil(client, prof)
    cliente = _registrar(client, "CliLibera")

    _contratar(client, cliente, perfil_id)
    _webhook_asaas(client, provedor_disponivel[-1], "PAYMENT_OVERDUE")

    assert _contratar(client, cliente, perfil_id).status_code == 201


def test_estorno_cancela_contrato_ja_ativo(client: TestClient, provedor_disponivel):
    prof = _registrar(client, "ProfEstorno")
    perfil_id = _criar_perfil(client, prof)
    cliente = _registrar(client, "CliEstorno")

    corpo = _data(_contratar(client, cliente, perfil_id))
    id_no_provedor = provedor_disponivel[-1]
    _webhook_asaas(client, id_no_provedor, "PAYMENT_RECEIVED")
    assert _contrato(corpo["contract_id"]).status == "active"

    _webhook_asaas(client, id_no_provedor, "PAYMENT_REFUNDED")
    assert _contrato(corpo["contract_id"]).status == "canceled"
