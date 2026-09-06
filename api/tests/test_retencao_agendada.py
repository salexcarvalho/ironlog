"""IronLog API — Retenção programada (`PDR.md` FR-097).

O requisito diz: "Política de retenção executa exclusão/anônimização programada
— job agendado com rastreabilidade e resultado por lote".

Estava meio feito, e a metade que faltava era a que importa. A rotina existia em
`app/scripts/privacy_maintenance.py`, com teste, e só rodava se alguém digitasse
`make privacy-maintenance`. Não havia agendamento em lugar nenhum: nem
`beat_schedule` no Celery, nem cron em Dockerfile, compose ou deploy. Em
produção isso significa dado que a política manda apagar permanecendo no banco
por tempo indeterminado — o oposto do que o requisito promete, e obrigação
legal, não preferência.

O que estes testes travam:

- a tarefa existe e está registrada no Celery pelo nome que a agenda invoca —
  agenda apontando para tarefa inexistente falha só em produção, de madrugada,
  onde ninguém está olhando;
- a agenda existe e é diária;
- a tarefa realmente chama a rotina e devolve o resultado por lote.

Marcador `lgpd`.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

pytest.importorskip("celery")

from celery.schedules import crontab

from app.core.config import settings
from app.scripts.privacy_maintenance import PrivacyMaintenanceResult
from app.workers.celery_app import celery_app
from app.workers.tasks import privacy_maintenance

pytestmark = pytest.mark.lgpd

NOME_DA_TAREFA = "ironlog.privacy_maintenance"
NOME_NA_AGENDA = "privacy-maintenance-diario"


def test_a_tarefa_esta_registrada_no_celery():
    """Agenda apontando para tarefa inexistente só falha de madrugada."""
    assert NOME_DA_TAREFA in celery_app.tasks, f"a agenda chama `{NOME_DA_TAREFA}` e o worker não conhece esse nome"


def test_existe_agenda_diaria_para_a_retencao():
    agenda = celery_app.conf.beat_schedule
    assert NOME_NA_AGENDA in agenda, "a rotina de retenção voltou a depender de alguém digitar `make`"

    entrada = agenda[NOME_NA_AGENDA]
    assert entrada["task"] == NOME_DA_TAREFA

    quando = entrada["schedule"]
    assert isinstance(quando, crontab), f"agenda precisa ser horária/diária, veio {type(quando)}"
    assert quando.hour == {settings.privacy_maintenance_hour_utc}
    assert quando.minute == {settings.privacy_maintenance_minute_utc}
    # Sem restrição de dia: roda todo dia.
    assert len(quando.day_of_week) == 7
    assert len(quando.day_of_month) == 31


def test_a_tarefa_chama_a_rotina_e_devolve_o_resultado_por_lote():
    """ "Resultado por lote" é parte do requisito, não enfeite."""
    with patch(
        "app.scripts.privacy_maintenance.run_once",
        return_value=PrivacyMaintenanceResult(anonymized_requests=7, deleted_audit_logs=1234),
    ) as rotina:
        resultado = privacy_maintenance()

    assert rotina.called, "a tarefa agendada não executou a rotina de retenção"
    assert resultado == {"anonymized_requests": 7, "deleted_audit_logs": 1234}


def test_desligar_a_agenda_e_uma_decisao_explicita(monkeypatch: pytest.MonkeyPatch):
    """Só faz sentido onde o job roda por fora — e exige mexer na configuração."""
    assert settings.privacy_maintenance_enabled is True, (
        "o padrão precisa ser ligado: retenção desligada por omissão é dado guardado além do prazo"
    )
