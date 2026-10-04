"""IronLog API — O deploy documentado precisa compor (`docs/deployment.md`).

O cabeçalho de `docker-compose.production.yml` documenta o comando de subida:

    docker compose -f docker-compose.yml -f docker-compose.production.yml up -d

Ele não funcionava. O serviço `api` tinha `container_name` fixo no arquivo base
e `deploy.replicas: 2` no overlay, e o Compose recusa o projeto inteiro nessa
combinação — `can't set container_name and api as container name must be
unique`. Não era um aviso: nada subia.

Um erro assim não aparece em teste de código nenhum. Aparece na hora de
publicar, que é o pior momento para descobrir.

Aqui a checagem é feita lendo os dois YAML, sem depender de o Docker estar
instalado onde a suíte roda.

Marcador `smoke`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("yaml")

import yaml

pytestmark = pytest.mark.smoke

RAIZ_DA_API = Path(__file__).resolve().parents[1]
BASE = RAIZ_DA_API / "docker-compose.yml"
PRODUCAO = RAIZ_DA_API / "docker-compose.production.yml"


def _servicos(caminho: Path) -> dict:
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))["services"]


def test_nenhum_servico_escalado_tem_nome_fixo_de_container():
    """`container_name` + `replicas` derruba o projeto inteiro, não só o serviço."""
    base = _servicos(BASE)
    producao = _servicos(PRODUCAO)

    conflitos = []
    for nome, definicao in producao.items():
        replicas = (definicao.get("deploy") or {}).get("replicas")
        if replicas is None:
            continue
        if "container_name" in (base.get(nome) or {}) or "container_name" in definicao:
            conflitos.append(f"{nome} (replicas={replicas})")

    assert conflitos == [], (
        "serviço com nome fixo de container pedindo réplicas — o Compose recusa o projeto: " + ", ".join(conflitos)
    )


def test_o_deploy_de_producao_sobe_o_celery():
    """`PDR.md` FR-097 pede retenção programada; sem estes dois, nada dispara.

    `beat` decide a hora e publica; `worker` executa. Faltando qualquer um, a
    agenda existe no código e não acontece nada em produção.
    """
    base = _servicos(BASE)
    producao = _servicos(PRODUCAO)

    for nome in ("celery-beat", "celery-worker"):
        assert nome in base, f"`{nome}` não está no compose base"
        assert nome in producao, f"`{nome}` não está no overlay de produção"

    assert "beat" in " ".join(base["celery-beat"]["command"].split())
    assert "worker" in " ".join(base["celery-worker"]["command"].split())


def test_o_relogio_do_beat_nao_e_replicado():
    """Dois `beat` publicariam cada execução agendada duas vezes."""
    producao = _servicos(PRODUCAO)
    replicas = (producao["celery-beat"].get("deploy") or {}).get("replicas")
    assert replicas == 1, f"`celery-beat` com {replicas} réplicas duplicaria a retenção diária"


def test_o_celery_alcanca_o_banco_e_o_broker():
    """Worker sem `DATABASE_URL_SYNC` falharia só na primeira execução agendada."""
    base = _servicos(BASE)
    for nome in ("celery-beat", "celery-worker"):
        ambiente = " ".join(base[nome]["environment"])
        assert "REDIS_URL" in ambiente, f"`{nome}` sem broker"
        assert "DATABASE_URL_SYNC" in ambiente, f"`{nome}` sem o banco síncrono, que é o que a rotina de retenção usa"
