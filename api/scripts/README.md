# API Scripts

Scripts operacionais da API, separados dos scripts gerais do repositório em [`../../scripts/`](../../scripts/) (ver [`../../.claude/scripts/README.md`](../../.claude/scripts/README.md)).

## DB / Seed

| Script | Propósito |
|---|---|
| `check_db.py` | Verifica conectividade com o banco |
| `check_gyms.py` | Lista academias (tenants) cadastradas |
| `seed_dashboard.py` | Popula dados de demonstração do dashboard |
| `seed_exercises_images.py` | Seed em massa de imagens da biblioteca de exercícios |
| `seed_exercise_descriptions.py` | Popula descrições de exercícios |
| `seed_workout_templates.py` | Cria templates de treino padrão |
| `list_users.py` | Debug — lista usuários |
| `debug_dashboard.py` | Debug — schema do dashboard |

## Monitoring / Ops

| Script | Propósito |
|---|---|
| `metrics_alert_check.py` | Verifica alertas de métricas |
| `staging_gate.py` | **Gate de deploy** — valida fluxo de auth (cookie/Bearer + CSRF) contra ambiente de staging antes de prosseguir. Referenciado em [`../../.claude/agents/devops-agent.md`](../../.claude/agents/devops-agent.md). Requer env vars `STAGING_API_BASE_URL`, `STAGING_EMAIL`, `STAGING_PASSWORD` (ver [`../../.claude/env.md`](../../.claude/env.md)). |
| `verify_api_security.py` | Verifica headers de segurança, CORS e auth |
| `verify_superadmin_v2.py` / `verify_superadmin_v3.py` | Validam estado de superadmin |

## Infra

| Item | Propósito |
|---|---|
| `nginx.conf` | Config de reverse proxy (staging/produção) |
| `init-db.sql` | Inicialização de schema SQL |
| `migrations/add_description_column.sql` | Migration SQL avulsa (fora do Alembic — checar se ainda é necessária ou se foi superada pela migration Alembic equivalente) |
| `certs/` | Armazenamento de certificados (vazio, só `.gitkeep`) |

## Uso

Scripts de seed/debug/verify são standalone — rodar diretamente com `python` (venv ativo, de `api/`). `staging_gate.py` é o único pensado para rodar como gate em pipeline de deploy, não como utilitário ad-hoc.
