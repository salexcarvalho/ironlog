"""IronLog API — Pagamentos (`API_PLAN.md` §8.5).

Três rotas: criar cobrança, receber o webhook do provedor, listar as cobranças
do usuário. Nenhuma existia — o motivo registrado no inventário era a escolha do
provedor, porque `POST /payments/webhook` não se escreve sem saber o formato e a
assinatura de quem chama.

Escolhidos dois, roteados pelo método: Pix e boleto no Asaas, cartão no Stripe.
Quem chama pede `method`; o nome do gateway não aparece no contrato.

Duas regras que valem mais que o resto deste arquivo:

**Cobrança só vira "paid" pelo webhook.** A resposta do checkout diz que a
cobrança foi criada, não que o dinheiro chegou. Marcar pago ali liberaria
premium para quem abriu a tela de pagamento e fechou.

**Webhook sem origem confirmada é recusado.** Sem segredo configurado, a rota
responde 401 em vez de aceitar: um webhook de pagamento que aceita qualquer
POST é uma porta para marcar qualquer cobrança como paga.
"""

from __future__ import annotations

import json
import uuid
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.core.errors import validation_error
from app.core.logger import logger
from app.models.marketplace import ProfessionalContractModel
from app.models.payment import METODOS, InvoiceModel
from app.models.user import UserModel
from app.services import payments as provedores

router = APIRouter()

#: Prazo padrão do boleto e do Pix criados aqui.
DIAS_ATE_O_VENCIMENTO = 3


class CheckoutRequest(BaseModel):
    #: O cliente escolhe **como pagar**, não em qual gateway. O roteamento é
    #: decisão da plataforma e pode mudar sem tocar em app nem dashboard.
    method: str = Field(description="pix | boleto | card")
    amount_cents: int = Field(gt=0, le=100_000_00)
    description: str = Field(min_length=3, max_length=300)
    currency: str = Field(default="BRL", min_length=3, max_length=3)


class CheckoutResponse(BaseModel):
    invoice_id: str
    provider: str
    method: str
    amount_cents: int
    currency: str
    status: str
    checkout_url: str | None


class InvoiceResponse(BaseModel):
    id: str
    provider: str
    method: str
    amount_cents: int
    currency: str
    status: str
    description: str
    checkout_url: str | None
    created_at: str
    paid_at: str | None


def _resposta_de_cobranca(linha: InvoiceModel) -> InvoiceResponse:
    return InvoiceResponse(
        id=linha.id,
        provider=linha.provider,
        method=linha.method,
        amount_cents=linha.amount_cents,
        currency=linha.currency,
        status=linha.status,
        description=linha.description,
        checkout_url=linha.checkout_url,
        created_at=linha.created_at.isoformat(),
        paid_at=linha.paid_at.isoformat() if linha.paid_at else None,
    )


async def _refletir_no_contrato(linha: InvoiceModel, novo_status: str, session: AsyncSession) -> None:
    """Espelha no contrato o que aconteceu com a fatura que o paga.

    A consultoria contratada fica `pending_payment` até aqui. Sem este passo, o
    contrato existiria, a cobrança seria paga e o cliente continuaria sem
    acesso — que é o mesmo que não ter construído a contratação.
    """
    resultado = await session.execute(
        select(ProfessionalContractModel).where(ProfessionalContractModel.invoice_id == linha.id)
    )
    contrato = resultado.scalar_one_or_none()
    if contrato is None:
        return

    if novo_status == "paid":
        contrato.status = "active"
    elif novo_status in ("failed", "canceled", "refunded"):
        # Contrato já ativo não é derrubado por um estorno automático: quem
        # devolve dinheiro de consultoria já prestada resolve caso a caso.
        if contrato.status != "active" or novo_status == "refunded":
            contrato.status = "canceled"
    else:
        return

    contrato.updated_at = utc_now_naive()
    session.add(contrato)


@router.post("/payments/checkout-session", response_model=CheckoutResponse)
async def create_checkout_session(
    body: CheckoutRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> CheckoutResponse:
    """Cria a cobrança no provedor do método e devolve a URL de checkout.

    A cobrança nasce `pending` e só sai disso pelo webhook. Devolver `paid`
    aqui liberaria o que foi comprado para quem apenas abriu a tela.
    """
    if body.method not in METODOS:
        raise validation_error(f"Método inválido: {body.method}. Use um de: {', '.join(METODOS)}.")

    vencimento = (utc_now_naive() + timedelta(days=DIAS_ATE_O_VENCIMENTO)).date().isoformat()
    try:
        provedor, criada = await provedores.criar_cobranca(
            metodo=body.method,
            descricao=body.description,
            valor_em_centavos=body.amount_cents,
            moeda=body.currency,
            email=user.email,
            referencia_do_cliente=user.id,
            vencimento=vencimento,
        )
    except provedores.PagamentoIndisponivelError as exc:
        # 503 e não 500: não é defeito do servidor, é dependência ausente ou
        # fora do ar, e a diferença muda o que o cliente faz a seguir.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    linha = InvoiceModel(
        id=f"inv_{uuid.uuid4().hex[:12]}",
        user_id=user.id,
        provider=provedor,
        provider_payment_id=criada.provider_payment_id,
        method=body.method,
        amount_cents=body.amount_cents,
        currency=body.currency.upper(),
        status="pending",
        description=body.description,
        checkout_url=criada.checkout_url,
    )
    session.add(linha)
    await session.commit()
    await session.refresh(linha)

    return CheckoutResponse(
        invoice_id=linha.id,
        provider=linha.provider,
        method=linha.method,
        amount_cents=linha.amount_cents,
        currency=linha.currency,
        status=linha.status,
        checkout_url=linha.checkout_url,
    )


@router.post("/payments/webhook")
async def payments_webhook(
    request: Request,
    session: AsyncSession = Depends(get_session),
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
    asaas_token: str | None = Header(default=None, alias="asaas-access-token"),
) -> dict[str, Any]:
    """Recebe eventos dos dois provedores na mesma rota.

    Qual provedor mandou sai do header presente, não de um parâmetro: quem
    chama é o provedor, e ele não vai preencher um campo nosso. Requisição sem
    nenhum dos dois headers é recusada antes de o corpo ser lido como JSON.
    """
    if stripe_signature is not None:
        provedor = "stripe"
    elif asaas_token is not None:
        provedor = "asaas"
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Requisição sem cabeçalho de origem de provedor de pagamento.",
        )

    corpo_cru = await request.body()
    try:
        if provedor == "stripe":
            provedores.conferir_stripe(stripe_signature, corpo_cru)
        else:
            provedores.conferir_asaas(asaas_token)
    except provedores.AssinaturaInvalidaError as exc:
        # O motivo exato fica no log. Dizer ao chamador qual das checagens
        # falhou ajuda quem está tentando adivinhar o segredo.
        logger.warning("Webhook de %s recusado: %s", provedor, exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Origem do webhook não confirmada.",
        ) from exc

    try:
        payload = json.loads(corpo_cru.decode("utf-8") or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corpo do webhook não é JSON válido.",
        ) from exc
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corpo do webhook não é um objeto.",
        )

    identificador, novo_status = provedores.ler_evento(provedor, payload)
    if identificador is None or novo_status is None:
        # Evento que não muda status — ou de um tipo que não acompanhamos.
        # Responder 200 é o que impede o provedor de reentregar em laço.
        return {"received": True, "updated": False}

    resultado = await session.execute(
        select(InvoiceModel).where(
            InvoiceModel.provider == provedor,
            InvoiceModel.provider_payment_id == identificador,
        )
    )
    linha = resultado.scalar_one_or_none()
    if linha is None:
        # Cobrança que não é nossa, ou de outro ambiente apontando para cá.
        # Também responde 200: reentregar não vai fazê-la aparecer.
        logger.warning("Webhook de %s para cobrança desconhecida: %s", provedor, identificador)
        return {"received": True, "updated": False}

    if linha.status == novo_status:
        # Reentrega do mesmo evento. Não é erro e não muda nada.
        return {"received": True, "updated": False}

    linha.status = novo_status
    linha.updated_at = utc_now_naive()
    if novo_status == "paid" and linha.paid_at is None:
        linha.paid_at = utc_now_naive()
    await _refletir_no_contrato(linha, novo_status, session)
    await session.commit()

    return {"received": True, "updated": True}


@router.get("/payments/invoices", response_model=list[InvoiceResponse])
async def list_invoices(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[InvoiceResponse]:
    """Cobranças de quem pediu, da mais recente para a mais antiga."""
    consulta = select(InvoiceModel).where(InvoiceModel.user_id == user.id)
    if status_filter:
        consulta = consulta.where(InvoiceModel.status == status_filter)

    resultado = await session.execute(consulta.order_by(InvoiceModel.created_at.desc()).limit(limit))
    return [_resposta_de_cobranca(linha) for linha in resultado.scalars().all()]
