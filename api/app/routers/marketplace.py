"""IronLog API — Marketplace router for professional profiles."""

import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.core.errors import validation_error
from app.models.consultation import ConsultationModel
from app.models.marketplace import (
    PLANOS_DE_CONTRATO,
    STATUS_QUE_BLOQUEIAM_NOVO,
    ProfessionalContractModel,
    ProfessionalProfileModel,
    ProfessionalReviewModel,
)
from app.models.payment import InvoiceModel
from app.models.user import UserModel
from app.services import payments as provedores

router = APIRouter()


class UpsertReviewRequest(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)


class UpsertProfessionalProfileRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=80)
    headline: str | None = Field(default=None, max_length=120)
    bio: str | None = Field(default=None, max_length=1200)
    specialties: list[str] = Field(default_factory=list, max_length=12)
    service_modes: list[str] = Field(default_factory=lambda: ["online"], max_length=3)
    city: str | None = Field(default=None, max_length=80)
    state: str | None = Field(default=None, max_length=40)
    years_experience: int | None = Field(default=None, ge=0, le=70)
    session_price_brl: float | None = Field(default=None, ge=0, le=10000)
    contact_url: str | None = Field(default=None, max_length=300)
    is_active: bool = True


def _normalize_tags(values: list[str]) -> list[str]:
    normalized = []
    for value in values:
        cleaned = value.strip()
        if not cleaned:
            continue
        if cleaned.lower() not in {v.lower() for v in normalized}:
            normalized.append(cleaned)
    return normalized


def _serialize_profile(profile: ProfessionalProfileModel, user: UserModel | None) -> dict:
    specialties = [s for s in profile.specialties_csv.split(",") if s]
    service_modes = [s for s in profile.service_modes_csv.split(",") if s]
    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "display_name": profile.display_name,
        "headline": profile.headline,
        "bio": profile.bio,
        "specialties": specialties,
        "service_modes": service_modes,
        "city": profile.city,
        "state": profile.state,
        "years_experience": profile.years_experience,
        "session_price_brl": profile.session_price_brl,
        "contact_url": profile.contact_url,
        "rating_avg": round(profile.rating_avg, 2),
        "rating_count": profile.rating_count,
        "is_active": profile.is_active,
        "created_at": profile.created_at.isoformat(),
        "updated_at": profile.updated_at.isoformat(),
        "user": {
            "id": user.id,
            "name": user.name,
            "avatar_url": user.avatar_url,
        }
        if user is not None
        else None,
    }


@router.get("/marketplace/professionals")
async def list_professionals(
    q: str | None = Query(default=None, max_length=80),
    specialty: str | None = Query(default=None, max_length=60),
    mode: str | None = Query(default=None, pattern="^(online|in_person)$"),
    city: str | None = Query(default=None, max_length=80),
    limit: int = Query(default=30, ge=1, le=100),
    _: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    query = (
        select(ProfessionalProfileModel, UserModel)
        .join(UserModel, ProfessionalProfileModel.user_id == UserModel.id)
        .where(ProfessionalProfileModel.is_active.is_(True))
        .order_by(
            ProfessionalProfileModel.rating_count.desc(),
            ProfessionalProfileModel.updated_at.desc(),
        )
        .limit(limit)
    )

    if q:
        term = f"%{q.strip()}%"
        query = query.where(
            ProfessionalProfileModel.display_name.ilike(term)
            | ProfessionalProfileModel.headline.ilike(term)
            | ProfessionalProfileModel.bio.ilike(term)
        )
    if specialty:
        query = query.where(ProfessionalProfileModel.specialties_csv.ilike(f"%{specialty.strip()}%"))
    if mode:
        query = query.where(ProfessionalProfileModel.service_modes_csv.ilike(f"%{mode.strip()}%"))
    if city:
        query = query.where(ProfessionalProfileModel.city.ilike(f"%{city.strip()}%"))

    rows = (await session.execute(query)).all()
    data = [_serialize_profile(profile, user) for profile, user in rows]
    return {"success": True, "data": data}


@router.get("/marketplace/professionals/me")
async def get_my_professional_profile(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    profile = (
        await session.execute(select(ProfessionalProfileModel).where(ProfessionalProfileModel.user_id == user.id))
    ).scalar_one_or_none()

    if profile is None:
        return {"success": True, "data": None}

    return {"success": True, "data": _serialize_profile(profile, user)}


@router.post("/marketplace/professionals/me")
async def upsert_my_professional_profile(
    payload: UpsertProfessionalProfileRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    existing = (
        await session.execute(select(ProfessionalProfileModel).where(ProfessionalProfileModel.user_id == user.id))
    ).scalar_one_or_none()

    specialties = _normalize_tags(payload.specialties)
    service_modes = _normalize_tags(payload.service_modes)
    if not service_modes:
        service_modes = ["online"]

    if existing is None:
        existing = ProfessionalProfileModel(
            id=f"pro_{uuid.uuid4().hex[:12]}",
            user_id=user.id,
            display_name=payload.display_name.strip(),
            headline=payload.headline.strip() if payload.headline else None,
            bio=payload.bio.strip() if payload.bio else None,
            specialties_csv=",".join(specialties),
            service_modes_csv=",".join(service_modes),
            city=payload.city.strip() if payload.city else None,
            state=payload.state.strip() if payload.state else None,
            years_experience=payload.years_experience,
            session_price_brl=payload.session_price_brl,
            contact_url=payload.contact_url.strip() if payload.contact_url else None,
            is_active=payload.is_active,
        )
        session.add(existing)
    else:
        existing.display_name = payload.display_name.strip()
        existing.headline = payload.headline.strip() if payload.headline else None
        existing.bio = payload.bio.strip() if payload.bio else None
        existing.specialties_csv = ",".join(specialties)
        existing.service_modes_csv = ",".join(service_modes)
        existing.city = payload.city.strip() if payload.city else None
        existing.state = payload.state.strip() if payload.state else None
        existing.years_experience = payload.years_experience
        existing.session_price_brl = payload.session_price_brl
        existing.contact_url = payload.contact_url.strip() if payload.contact_url else None
        existing.is_active = payload.is_active
        existing.updated_at = utc_now_naive()

    await session.commit()
    await session.refresh(existing)

    return {"success": True, "data": _serialize_profile(existing, user)}


@router.get("/marketplace/professionals/{professional_id}")
async def get_professional_profile(
    professional_id: str,
    _: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    row = (
        await session.execute(
            select(ProfessionalProfileModel, UserModel)
            .join(UserModel, ProfessionalProfileModel.user_id == UserModel.id)
            .where(
                ProfessionalProfileModel.id == professional_id,
                ProfessionalProfileModel.is_active.is_(True),
            )
        )
    ).first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Professional profile not found",
        )

    profile, user = row
    return {"success": True, "data": _serialize_profile(profile, user)}


# ── Avaliações ──
#
# `rating_avg` e `rating_count` eram servidos ao app, exibidos como estrelas e
# usados para ordenar a listagem — e nenhum código os escrevia. Todo
# profissional aparecia com 0.0 e a ordenação por nota era inerte.
#
# `API_PLAN.md` §8.1 prevê `GET /professionals/:id/reviews`.


def _serialize_review(review: ProfessionalReviewModel, author: UserModel | None) -> dict:
    return {
        "id": review.id,
        "rating": review.rating,
        "comment": review.comment,
        "consultation_id": review.consultation_id,
        "created_at": review.created_at.isoformat(),
        "updated_at": review.updated_at.isoformat(),
        "author": {
            "id": author.id,
            "name": author.name,
            "avatar_url": author.avatar_url,
        }
        if author is not None
        else None,
    }


async def _recalcular_nota(session: AsyncSession, profile: ProfessionalProfileModel) -> None:
    """Recalcula a média a partir das linhas, em vez de acumular incrementos.

    Acumular tornaria a edição e a remoção de avaliação um problema de
    consistência; a contagem é pequena e a query é indexada.
    """
    resultado = await session.execute(
        select(func.count(ProfessionalReviewModel.id), func.avg(ProfessionalReviewModel.rating)).where(
            ProfessionalReviewModel.professional_profile_id == profile.id
        )
    )
    total, media = resultado.one()
    profile.rating_count = int(total or 0)
    profile.rating_avg = float(media or 0.0)
    profile.updated_at = utc_now_naive()
    session.add(profile)


async def _buscar_perfil(session: AsyncSession, professional_id: str) -> ProfessionalProfileModel:
    perfil = (
        await session.execute(select(ProfessionalProfileModel).where(ProfessionalProfileModel.id == professional_id))
    ).scalar_one_or_none()
    if perfil is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Professional not found")
    return perfil


@router.get("/marketplace/professionals/{professional_id}/reviews")
async def list_professional_reviews(
    professional_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    session: AsyncSession = Depends(get_session),
):
    """Avaliações de um profissional. Público: é o sinal de confiança da vitrine."""
    perfil = await _buscar_perfil(session, professional_id)

    total = int(
        (
            await session.execute(
                select(func.count(ProfessionalReviewModel.id)).where(
                    ProfessionalReviewModel.professional_profile_id == perfil.id
                )
            )
        ).scalar()
        or 0
    )

    linhas = (
        await session.execute(
            select(ProfessionalReviewModel, UserModel)
            .join(UserModel, ProfessionalReviewModel.client_user_id == UserModel.id, isouter=True)
            .where(ProfessionalReviewModel.professional_profile_id == perfil.id)
            .order_by(ProfessionalReviewModel.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    return {
        "success": True,
        "data": {
            "items": [_serialize_review(review, autor) for review, autor in linhas],
            "total": total,
            "page": page,
            "page_size": page_size,
            "rating_avg": round(perfil.rating_avg, 2),
            "rating_count": perfil.rating_count,
        },
    }


@router.post("/marketplace/professionals/{professional_id}/reviews")
async def upsert_professional_review(
    professional_id: str,
    payload: UpsertReviewRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Avalia um profissional. Exige ter tido consultoria com ele.

    Sem esse vínculo qualquer conta avaliaria qualquer profissional, e a nota
    — que ordena a vitrine — viraria alvo fácil. Avaliar de novo substitui a
    nota anterior, em vez de somar outra linha.
    """
    perfil = await _buscar_perfil(session, professional_id)

    if perfil.user_id == user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot review your own profile")

    consulta = (
        (
            await session.execute(
                select(ConsultationModel)
                .where(
                    ConsultationModel.professional_profile_id == perfil.id,
                    ConsultationModel.client_user_id == user.id,
                )
                .order_by(ConsultationModel.created_at.desc())
            )
        )
        .scalars()
        .first()
    )
    if consulta is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only clients who had a consultation can review this professional",
        )

    existente = (
        await session.execute(
            select(ProfessionalReviewModel).where(
                ProfessionalReviewModel.professional_profile_id == perfil.id,
                ProfessionalReviewModel.client_user_id == user.id,
            )
        )
    ).scalar_one_or_none()

    if existente is None:
        existente = ProfessionalReviewModel(
            id=f"rev_{uuid.uuid4().hex[:12]}",
            professional_profile_id=perfil.id,
            client_user_id=user.id,
            consultation_id=consulta.id,
            rating=payload.rating,
            comment=(payload.comment or "").strip() or None,
        )
    else:
        existente.rating = payload.rating
        existente.comment = (payload.comment or "").strip() or None
        existente.updated_at = utc_now_naive()
    session.add(existente)
    await session.flush()

    await _recalcular_nota(session, perfil)
    await session.commit()
    await session.refresh(existente)
    await session.refresh(perfil)

    return {
        "success": True,
        "data": {
            **_serialize_review(existente, user),
            "professional_rating_avg": round(perfil.rating_avg, 2),
            "professional_rating_count": perfil.rating_count,
        },
    }


# ── Contratação de consultoria (`API_PLAN.md` §8.1) ──


class ContractProfessionalRequest(BaseModel):
    """Corpo de `POST .../contract`.

    A spec ilustra o corpo com `payment_method_id: "pm_card_visa"`, que
    pressupõe cartão salvo e tokenizado. Não é o fluxo desta API: a cobrança
    nasce como sessão de checkout, e quem paga vai à URL devolvida. Aceitar um
    `payment_method_id` que o handler ignorasse seria pior que não aceitá-lo —
    o cliente acharia ter escolhido a forma de pagamento. Aqui se escolhe o
    **método**, como em `POST /payments/checkout-session`.
    """

    plan: str = Field(description=" | ".join(PLANOS_DE_CONTRATO))
    method: str = Field(default="pix", description="pix | boleto | card")


class ContractProfessionalResponse(BaseModel):
    contract_id: str
    status: str
    plan: str
    sessions_included: int
    starts_at: str
    ends_at: str
    amount_cents: int
    currency: str
    invoice_id: str
    checkout_url: str | None


@router.post("/marketplace/professionals/{professional_id}/contract", status_code=201)
async def contract_professional(
    professional_id: str,
    body: ContractProfessionalRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ContractProfessionalResponse:
    """Contrata um profissional: cria o contrato e a cobrança que o ativa.

    Três decisões que valem mais que o resto do handler:

    **O contrato nasce `pending_payment`.** O exemplo da spec mostra
    `status: "active"` já na resposta da contratação. Isso entregaria a
    consultoria a quem apenas abriu a tela de pagamento. A ativação é do
    webhook do provedor, no mesmo lugar onde a fatura vira `paid`.

    **O preço vem do perfil.** `session_price_brl` é o que o profissional
    cadastra; o plano diz quantas sessões. Profissional que não publicou preço
    não pode ser contratado — cobrar um valor arbitrado pela plataforma seria
    inventar o preço de outra pessoa.

    **Contrato vigente bloqueia um segundo.** Sem isso, dois toques no botão
    viram duas cobranças.
    """
    if body.plan not in PLANOS_DE_CONTRATO:
        raise validation_error(f"Plano inválido: {body.plan}. Use um de: {', '.join(PLANOS_DE_CONTRATO)}.")

    perfil = await _buscar_perfil(session, professional_id)

    if perfil.user_id == user.id:
        raise validation_error("Não é possível contratar a si mesmo.")
    if not perfil.is_active:
        raise validation_error("Este profissional não está aceitando contratações.")
    if not perfil.session_price_brl:
        raise validation_error("Este profissional ainda não publicou o preço da sessão.")

    vigente = (
        await session.execute(
            select(ProfessionalContractModel).where(
                ProfessionalContractModel.professional_profile_id == perfil.id,
                ProfessionalContractModel.client_user_id == user.id,
                ProfessionalContractModel.status.in_(STATUS_QUE_BLOQUEIAM_NOVO),
            )
        )
    ).scalar_one_or_none()
    if vigente is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Já existe um contrato {vigente.status} com este profissional.",
        )

    sessoes, dias = PLANOS_DE_CONTRATO[body.plan]
    # Centavos são inteiros o caminho inteiro: `session_price_brl` é float, e
    # 149.90 * 4 em ponto flutuante não fecha a conta com o que é cobrado.
    valor_em_centavos = round(perfil.session_price_brl * 100) * sessoes

    agora = utc_now_naive()
    descricao = f"Consultoria com {perfil.display_name} — {sessoes} sessão(ões)"
    try:
        provedor, criada = await provedores.criar_cobranca(
            metodo=body.method,
            descricao=descricao,
            valor_em_centavos=valor_em_centavos,
            moeda="BRL",
            email=user.email,
            referencia_do_cliente=user.id,
            vencimento=(agora + timedelta(days=3)).date().isoformat(),
        )
    except provedores.PagamentoIndisponivelError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    fatura = InvoiceModel(
        id=f"inv_{uuid.uuid4().hex[:12]}",
        user_id=user.id,
        provider=provedor,
        provider_payment_id=criada.provider_payment_id,
        method=body.method,
        amount_cents=valor_em_centavos,
        currency="BRL",
        status="pending",
        description=descricao,
        checkout_url=criada.checkout_url,
    )
    session.add(fatura)
    # A fatura vai ao banco antes do contrato, e não junto: no mesmo flush o
    # SQLAlchemy ordena os INSERTs por tabela, e `professional_contracts` pode
    # sair antes de `invoices` — a chave estrangeira estoura. SQLite não confere
    # FK por padrão e engolia isso; o Postgres do CI não.
    await session.flush()

    contrato = ProfessionalContractModel(
        id=f"con_{uuid.uuid4().hex[:12]}",
        professional_profile_id=perfil.id,
        client_user_id=user.id,
        plan=body.plan,
        sessions_included=sessoes,
        amount_cents=valor_em_centavos,
        currency="BRL",
        status="pending_payment",
        invoice_id=fatura.id,
        starts_at=agora,
        ends_at=agora + timedelta(days=dias),
    )
    session.add(contrato)
    await session.commit()
    await session.refresh(contrato)

    return ContractProfessionalResponse(
        contract_id=contrato.id,
        status=contrato.status,
        plan=contrato.plan,
        sessions_included=contrato.sessions_included,
        starts_at=contrato.starts_at.isoformat(),
        ends_at=contrato.ends_at.isoformat(),
        amount_cents=contrato.amount_cents,
        currency=contrato.currency,
        invoice_id=fatura.id,
        checkout_url=fatura.checkout_url,
    )
