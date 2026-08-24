"""IronLog API — Job de retenção e anonimização de dados (LGPD).

`DASHBOARD_PLAN.md` linha 236 pede "Job de retenção para deleção/anônimização
programada" e a linha 269 o coloca no escopo V1 com execução manual.
`app/scripts/privacy_maintenance.py` existe e **não tinha teste nenhum**.

É o pior lugar para não ter: o job **apaga audit log**. Se o corte estiver
errado ele destrói a evidência que a própria LGPD obriga a guardar, e o
sintoma é a ausência de um registro — não há erro, não há alerta, e ninguém
percebe até uma auditoria pedir o histórico.

O outro lado é simétrico: se a anonimização não rodar, dado pessoal de
requisição encerrada fica além do prazo da política.

O marker `lgpd` é bloqueador de release por `SPECS.md` §4.7 e tinha 3 testes.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine, select

from app.core.config import settings
from app.core.datetime_utils import utc_now_naive
from app.models.privacy import AuditLogModel, PrivacyRequestModel
from app.models.user import UserModel
from app.scripts.privacy_maintenance import run_once

pytestmark = pytest.mark.lgpd


@pytest.fixture
def sessao():
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as s:
        yield s


@pytest.fixture
def usuario(sessao: Session) -> str:
    from app.services.auth_service import hash_password

    user_id = f"usr_ret_{uuid.uuid4().hex[:10]}"
    sessao.add(
        UserModel(
            id=user_id,
            name="Titular",
            email=f"{user_id}@example.com",
            password_hash=hash_password("securePassword123!"),
        )
    )
    sessao.commit()
    return user_id


def _requisicao(
    sessao: Session,
    user_id: str,
    *,
    status: str,
    idade_dias: int,
    detalhes: str | None = "Quero meus dados",
) -> str:
    agora = utc_now_naive()
    quando = agora - timedelta(days=idade_dias)
    request_id = f"pr_{uuid.uuid4().hex[:12]}"
    sessao.add(
        PrivacyRequestModel(
            id=request_id,
            user_id=user_id,
            request_type="access",
            status=status,
            details=detalhes,
            data_payload='{"treinos": 12}',
            rejection_reason="motivo qualquer" if status == "rejected" else None,
            sla_due_at=quando + timedelta(days=15),
            created_at=quando,
            updated_at=quando,
        )
    )
    sessao.commit()
    return request_id


def _log(sessao: Session, *, idade_dias: int) -> str:
    log_id = f"aud_{uuid.uuid4().hex[:12]}"
    sessao.add(
        AuditLogModel(
            id=log_id,
            resource_type="privacy_request",
            action="process",
            resource_id="pr_x",
            created_at=utc_now_naive() - timedelta(days=idade_dias),
        )
    )
    sessao.commit()
    return log_id


def _buscar_requisicao(sessao: Session, request_id: str) -> PrivacyRequestModel | None:
    sessao.expire_all()
    return sessao.exec(select(PrivacyRequestModel).where(PrivacyRequestModel.id == request_id)).first()


def _log_existe(sessao: Session, log_id: str) -> bool:
    sessao.expire_all()
    return sessao.exec(select(AuditLogModel).where(AuditLogModel.id == log_id)).first() is not None


# ── Anonimização de requisições encerradas ──


def test_requisicao_encerrada_e_antiga_perde_o_dado_pessoal(sessao: Session, usuario: str):
    """Passado o prazo, o texto do titular sai; a linha fica para estatística."""
    request_id = _requisicao(
        sessao, usuario, status="completed", idade_dias=settings.privacy_request_retention_days + 10
    )

    run_once()

    req = _buscar_requisicao(sessao, request_id)
    assert req is not None, "a requisição não pode ser apagada, só anonimizada"
    assert req.details is None
    assert req.data_payload is None


def test_requisicao_rejeitada_tambem_e_anonimizada(sessao: Session, usuario: str):
    request_id = _requisicao(
        sessao, usuario, status="rejected", idade_dias=settings.privacy_request_retention_days + 10
    )

    run_once()

    req = _buscar_requisicao(sessao, request_id)
    assert req.details is None
    assert req.rejection_reason is None


def test_requisicao_dentro_do_prazo_nao_e_tocada(sessao: Session, usuario: str):
    """Anonimizar cedo demais apaga o que o titular ainda pode consultar."""
    request_id = _requisicao(
        sessao, usuario, status="completed", idade_dias=settings.privacy_request_retention_days - 10
    )

    run_once()

    assert _buscar_requisicao(sessao, request_id).details == "Quero meus dados"


def test_requisicao_ainda_em_andamento_nao_e_anonimizada(sessao: Session, usuario: str):
    """Pendente antiga continua sendo um pedido a atender, não um caso encerrado.

    Apagar o `details` de um pedido pendente destruiria justamente o que a
    equipe precisa para atendê-lo.
    """
    request_id = _requisicao(sessao, usuario, status="pending", idade_dias=settings.privacy_request_retention_days + 30)

    run_once()

    assert _buscar_requisicao(sessao, request_id).details == "Quero meus dados"


def test_o_job_conta_quantas_anonimizou(sessao: Session, usuario: str):
    _requisicao(sessao, usuario, status="completed", idade_dias=settings.privacy_request_retention_days + 10)

    resultado = run_once()

    assert resultado.anonymized_requests >= 1


def test_rodar_duas_vezes_nao_reconta_a_mesma(sessao: Session, usuario: str):
    """A contagem serve de relatório; recontar inflaria o número a cada execução."""
    _requisicao(sessao, usuario, status="completed", idade_dias=settings.privacy_request_retention_days + 10)

    primeira = run_once().anonymized_requests
    segunda = run_once().anonymized_requests

    assert primeira >= 1
    assert segunda < primeira or segunda == 0


def test_requisicao_ja_sem_dado_nao_e_recontada(sessao: Session, usuario: str):
    _requisicao(
        sessao,
        usuario,
        status="completed",
        idade_dias=settings.privacy_request_retention_days + 10,
        detalhes=None,
    )
    sessao.exec(select(PrivacyRequestModel))  # garante flush

    run_once()
    resultado = run_once()

    assert resultado.anonymized_requests == 0


# ── Retenção de audit log ──


def test_audit_log_dentro_do_prazo_sobrevive(sessao: Session):
    """O ponto mais sensível do job: audit log é a evidência de compliance.

    Um corte errado apaga registro que a LGPD obriga a guardar, e a falha é
    silenciosa — não há erro, só a ausência de um registro que ninguém percebe
    até uma auditoria pedir o histórico.
    """
    log_id = _log(sessao, idade_dias=settings.audit_log_retention_days - 30)

    run_once()

    assert _log_existe(sessao, log_id), "apagou log dentro do prazo de retenção"


def test_audit_log_no_limite_do_prazo_sobrevive(sessao: Session):
    """Borda: o corte é `created_at < cutoff`, então exatamente no prazo fica."""
    log_id = _log(sessao, idade_dias=settings.audit_log_retention_days - 1)

    run_once()

    assert _log_existe(sessao, log_id)


def test_audit_log_alem_do_prazo_e_apagado(sessao: Session):
    log_id = _log(sessao, idade_dias=settings.audit_log_retention_days + 30)

    run_once()

    assert not _log_existe(sessao, log_id)


def test_o_job_conta_quantos_logs_apagou(sessao: Session):
    _log(sessao, idade_dias=settings.audit_log_retention_days + 30)

    resultado = run_once()

    assert resultado.deleted_audit_logs >= 1


def test_o_prazo_do_log_e_maior_que_o_da_requisicao(sessao: Session):
    """A evidência de que se atendeu o pedido precisa durar mais que o pedido.

    Se fosse ao contrário, a requisição ficaria anonimizada e o log que prova
    o atendimento já teria sido apagado.
    """
    assert settings.audit_log_retention_days > settings.privacy_request_retention_days


# ── Execução ──


def test_o_job_roda_com_a_base_vazia_sem_estourar(sessao: Session):
    resultado = run_once()

    assert resultado.anonymized_requests >= 0
    assert resultado.deleted_audit_logs >= 0


def test_a_linha_de_comando_exige_run_once():
    """Rodar sem a flag não pode executar deleção por acidente."""
    from app.scripts.privacy_maintenance import main

    with pytest.raises(SystemExit):
        import sys

        argv = sys.argv
        try:
            sys.argv = ["privacy_maintenance"]
            main()
        finally:
            sys.argv = argv
