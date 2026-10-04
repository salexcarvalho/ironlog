"""IronLog API — Provedores de pagamento (Asaas e Stripe).

Dois provedores, roteados pelo método que o cliente pede: Pix e boleto no
Asaas, cartão no Stripe. Quem chama pede `method`, nunca o nome do gateway —
trocar de provedor é uma linha em `PROVEDOR_POR_METODO` e não mexe no app nem
no dashboard.

O que este módulo isola:

- **criar cobrança** em cada provedor, devolvendo sempre a mesma tupla
  (id no provedor, URL de checkout);
- **conferir de quem veio** o webhook, que é onde os dois diferem de verdade.

Sobre a conferência, que é a parte que precisa estar certa:

O Asaas usa um token estático no header `asaas-access-token`, definido no
cadastro do webhook. A comparação é feita em tempo constante — comparar com
`==` vaza o prefixo correto pelo tempo de resposta, um caractere por
tentativa.

O Stripe assina cada entrega: `Stripe-Signature: t=<epoch>,v1=<hmac>`, com o
HMAC-SHA256 de `"{t}.{corpo cru}"`. O `t` entra no cálculo justamente para que
uma requisição capturada não sirva depois, e por isso ele também é conferido
contra o relógio: fora da janela de tolerância, recusa. Sem essa checagem, quem
gravasse uma entrega legítima poderia reenviá-la para sempre.

Nenhuma credencial tem valor padrão. Sem credencial, criar cobrança falha com
mensagem dizendo o que falta, e o webhook daquele provedor recusa tudo — o que
é o oposto de aceitar sem conferir, que é como um webhook vira porta aberta.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings
from app.core.logger import logger
from app.models.payment import PROVEDOR_POR_METODO


class PagamentoIndisponivelError(RuntimeError):
    """Provedor não configurado ou fora do ar. Vira 503, não 500."""


class AssinaturaInvalidaError(ValueError):
    """Webhook que não provou vir do provedor."""


@dataclass(frozen=True)
class CobrancaCriada:
    provider_payment_id: str
    checkout_url: str | None


def provedor_para(metodo: str) -> str:
    provedor = PROVEDOR_POR_METODO.get(metodo)
    if provedor is None:
        raise PagamentoIndisponivelError(f"Método não suportado: {metodo}")
    return provedor


def provedor_configurado(provedor: str) -> bool:
    if provedor == "stripe":
        return bool(settings.stripe_secret_key)
    if provedor == "asaas":
        return bool(settings.asaas_api_key)
    return False


# ── Criação de cobrança ──


async def _criar_no_stripe(
    *,
    descricao: str,
    valor_em_centavos: int,
    moeda: str,
    email: str,
    cliente: httpx.AsyncClient,
) -> CobrancaCriada:
    """Checkout Session do Stripe, em modo de pagamento único."""
    resposta = await cliente.post(
        f"{settings.stripe_base_url}/checkout/sessions",
        headers={"Authorization": f"Bearer {settings.stripe_secret_key}"},
        data={
            "mode": "payment",
            "customer_email": email,
            "line_items[0][quantity]": "1",
            "line_items[0][price_data][currency]": moeda.lower(),
            "line_items[0][price_data][unit_amount]": str(valor_em_centavos),
            "line_items[0][price_data][product_data][name]": descricao,
        },
    )
    resposta.raise_for_status()
    corpo = resposta.json()
    return CobrancaCriada(provider_payment_id=corpo["id"], checkout_url=corpo.get("url"))


async def _criar_no_asaas(
    *,
    descricao: str,
    valor_em_centavos: int,
    metodo: str,
    referencia_do_cliente: str,
    vencimento: str,
    cliente: httpx.AsyncClient,
) -> CobrancaCriada:
    """Cobrança no Asaas. `billingType` PIX ou BOLETO conforme o método."""
    resposta = await cliente.post(
        f"{settings.asaas_base_url}/payments",
        headers={"access_token": settings.asaas_api_key or ""},
        json={
            "customer": referencia_do_cliente,
            "billingType": "PIX" if metodo == "pix" else "BOLETO",
            # O Asaas trabalha em reais, não em centavos.
            "value": round(valor_em_centavos / 100, 2),
            "dueDate": vencimento,
            "description": descricao,
        },
    )
    resposta.raise_for_status()
    corpo = resposta.json()
    return CobrancaCriada(
        provider_payment_id=corpo["id"],
        checkout_url=corpo.get("invoiceUrl") or corpo.get("bankSlipUrl"),
    )


async def criar_cobranca(
    *,
    metodo: str,
    descricao: str,
    valor_em_centavos: int,
    moeda: str,
    email: str,
    referencia_do_cliente: str,
    vencimento: str,
    cliente: httpx.AsyncClient | None = None,
) -> tuple[str, CobrancaCriada]:
    """Cria a cobrança no provedor do método. Devolve (provedor, cobrança)."""
    provedor = provedor_para(metodo)
    if not provedor_configurado(provedor):
        raise PagamentoIndisponivelError(
            f"Pagamento por {metodo} indisponível: credencial do provedor não configurada no servidor."
        )

    fechar = cliente is None
    cliente = cliente or httpx.AsyncClient(timeout=20.0)
    try:
        if provedor == "stripe":
            criada = await _criar_no_stripe(
                descricao=descricao,
                valor_em_centavos=valor_em_centavos,
                moeda=moeda,
                email=email,
                cliente=cliente,
            )
        else:
            criada = await _criar_no_asaas(
                descricao=descricao,
                valor_em_centavos=valor_em_centavos,
                metodo=metodo,
                referencia_do_cliente=referencia_do_cliente,
                vencimento=vencimento,
                cliente=cliente,
            )
    except httpx.HTTPError as exc:
        # A mensagem do provedor pode trazer id de conta e detalhe de
        # credencial. Vai para o log; quem chamou recebe o genérico.
        logger.error("Falha ao criar cobrança em %s: %s", provedor, exc, exc_info=exc)
        raise PagamentoIndisponivelError(f"Não foi possível criar a cobrança em {provedor}. Tente novamente.") from exc
    finally:
        if fechar:
            await cliente.aclose()

    return provedor, criada


# ── Conferência de origem do webhook ──


def conferir_asaas(token_recebido: str | None) -> None:
    """Token estático no header `asaas-access-token`."""
    if not settings.asaas_webhook_token:
        raise AssinaturaInvalidaError("Webhook do Asaas não está configurado no servidor.")
    if not token_recebido:
        raise AssinaturaInvalidaError("Requisição sem o header asaas-access-token.")
    if not hmac.compare_digest(settings.asaas_webhook_token, token_recebido):
        raise AssinaturaInvalidaError("Token do Asaas não confere.")


def _partes_da_assinatura(cabecalho: str) -> tuple[str | None, list[str]]:
    """`t=123,v1=abc,v1=def` → ("123", ["abc", "def"]).

    Mais de um `v1` acontece durante a rotação do segredo, e os dois valem.
    """
    timestamp: str | None = None
    assinaturas: list[str] = []
    for parte in cabecalho.split(","):
        chave, _, valor = parte.strip().partition("=")
        if chave == "t":
            timestamp = valor
        elif chave == "v1":
            assinaturas.append(valor)
    return timestamp, assinaturas


def conferir_stripe(cabecalho: str | None, corpo_cru: bytes, agora: float | None = None) -> None:
    """`Stripe-Signature: t=<epoch>,v1=<hmac>` sobre `"{t}.{corpo}"`."""
    if not settings.stripe_webhook_secret:
        raise AssinaturaInvalidaError("Webhook do Stripe não está configurado no servidor.")
    if not cabecalho:
        raise AssinaturaInvalidaError("Requisição sem o header Stripe-Signature.")

    timestamp, assinaturas = _partes_da_assinatura(cabecalho)
    if not timestamp or not assinaturas:
        raise AssinaturaInvalidaError("Header Stripe-Signature malformado.")

    try:
        momento = int(timestamp)
    except ValueError as exc:
        raise AssinaturaInvalidaError("Timestamp do Stripe-Signature não é um número.") from exc

    # Sem esta checagem, uma entrega legítima capturada poderia ser reenviada
    # para sempre: a assinatura continua válida, porque o corpo não mudou.
    agora = time.time() if agora is None else agora
    if abs(agora - momento) > settings.stripe_webhook_tolerance_seconds:
        raise AssinaturaInvalidaError("Requisição fora da janela de tolerância.")

    esperada = hmac.new(
        settings.stripe_webhook_secret.encode("utf-8"),
        f"{timestamp}.".encode() + corpo_cru,
        hashlib.sha256,
    ).hexdigest()

    if not any(hmac.compare_digest(esperada, recebida) for recebida in assinaturas):
        raise AssinaturaInvalidaError("Assinatura do Stripe não confere.")


# ── Leitura do evento ──

#: Eventos que marcam a cobrança como paga. Fora desta lista nada vira "paid":
#: `PAYMENT_CREATED` e `checkout.session.completed` sem pagamento confirmado
#: significam cobrança emitida, não dinheiro recebido.
PAGOU = {
    "asaas": {"PAYMENT_RECEIVED", "PAYMENT_CONFIRMED"},
    "stripe": {"checkout.session.completed", "payment_intent.succeeded"},
}

FALHOU = {
    "asaas": {"PAYMENT_OVERDUE", "PAYMENT_CREDIT_CARD_CAPTURE_REFUSED", "PAYMENT_DELETED"},
    "stripe": {"payment_intent.payment_failed", "checkout.session.expired"},
}

DEVOLVEU = {
    "asaas": {"PAYMENT_REFUNDED"},
    "stripe": {"charge.refunded"},
}


def ler_evento(provedor: str, payload: dict[str, Any]) -> tuple[str | None, str | None]:
    """(id da cobrança no provedor, novo status) — ou (None, None) se ignorar.

    Evento desconhecido não é erro: os dois provedores mandam dezenas de tipos,
    e recusar os que não interessam faria o provedor reentregar em laço.
    """
    if provedor == "asaas":
        evento = payload.get("event")
        pagamento = payload.get("payment") or {}
        identificador = pagamento.get("id")
    else:
        evento = payload.get("type")
        objeto = ((payload.get("data") or {}).get("object")) or {}
        identificador = objeto.get("id")

    if not identificador or not evento:
        return None, None
    if evento in PAGOU[provedor]:
        return identificador, "paid"
    if evento in FALHOU[provedor]:
        return identificador, "failed"
    if evento in DEVOLVEU[provedor]:
        return identificador, "refunded"
    return identificador, None
