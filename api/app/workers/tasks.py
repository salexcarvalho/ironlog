"""Celery tasks.

Além do smoke task (PR 2.1 em ``docs/platform-v2/02-async-preaggregation.md``),
aqui está o job de retenção do `PDR.md` FR-097. As tarefas de pré-agregação
(``recompute_overview_daily``, ``enqueue_invalidations``,
``nightly_full_refresh``) continuam pendentes das PRs 2.2/2.3.
"""

from __future__ import annotations

from app.core.logger import logger
from app.workers.celery_app import celery_app


@celery_app.task(name="ironlog.ping")
def ping() -> str:
    """Health-check task. Returns ``"pong"`` so that
    ``celery -A app.workers call ironlog.ping`` confirms broker/worker wiring.
    """
    return "pong"


@celery_app.task(name="ironlog.privacy_maintenance")
def privacy_maintenance() -> dict[str, int]:
    """Retenção e anonimização programadas (`PDR.md` FR-097).

    A rotina já existia e era testada; o que faltava era alguém chamá-la. Ela
    só rodava por `make privacy-maintenance`, digitado à mão, e não havia
    agendamento em lugar nenhum — nem aqui, nem em cron de deploy. Em produção
    isso significa dado que a política de retenção manda apagar permanecendo no
    banco por tempo indeterminado, que é o oposto do que o requisito promete.

    O import é feito aqui dentro, e não no topo: o módulo abre conexão com o
    banco ao rodar, e o worker carrega este arquivo na inicialização.
    """
    from app.scripts.privacy_maintenance import run_once

    resultado = run_once()
    # O requisito pede "resultado por lote". Sem esta linha, uma execução que
    # não apagou nada e uma que apagou dez mil registros seriam indistinguíveis
    # depois do fato.
    logger.info(
        "Retenção executada: %s pedidos anonimizados, %s registros de auditoria apagados",
        resultado.anonymized_requests,
        resultado.deleted_audit_logs,
    )
    return {
        "anonymized_requests": resultado.anonymized_requests,
        "deleted_audit_logs": resultado.deleted_audit_logs,
    }
