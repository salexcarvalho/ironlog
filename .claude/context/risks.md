# Risks

## Critical

### RISK-001: Tenant Data Leakage
**Description:** Queries sem escopo de `gym_id` vazam dados entre academias (tenants).
**Area:** `api/app/routers/`, `api/app/models/`
**Mitigation:** Code review obrigatório em toda nova query. Testes de isolamento em `api/tests/test_tenant_isolation.py`.
**Status:** Monitoring

### RISK-002: JWT Secret em Produção
**Description:** `.env.example` usa `SECRET_KEY=change-me-to-random-string-in-production` — se copiado sem alteração para produção, tokens são facilmente forjáveis.
**Area:** `api/.env.example`, deployment
**Mitigation:** Gerar secret forte antes de deploy. Verificar `.env` de produção.
**Status:** Attention Required

### RISK-003: .codex Arquivo Vazio — Conflito Estrutural
**Description:** Existe um arquivo vazio chamado `.codex` na raiz. Isso impede a criação do diretório `.codex/` para configurações do Codex CLI.
**Area:** Raiz do projeto
**Mitigation:** Renomear ou deletar `.codex` arquivo e recriar como diretório. Requer ação manual.
**Status:** Open

## High

### RISK-004: Ausência de Testes Unitários no Dashboard
**Description:** Dashboard tem apenas testes E2E (Playwright). Sem testes unitários de componentes ou hooks.
**Area:** `dashboard/`
**Mitigation:** Adicionar Vitest + Testing Library para testes unitários.
**Status:** Technical Debt

### RISK-005: CORS em Desenvolvimento Pode Estar Permissivo
**Description:** Configuração de CORS em desenvolvimento pode aceitar qualquer origem.
**Area:** `api/app/main.py`
**Mitigation:** Verificar `CORS_ORIGINS` em `.env` de produção. Nunca usar `*` em produção.
**Status:** Needs Audit

### RISK-006: Rate Limiting Não Auditado
**Description:** Rate limits configurados via slowapi mas thresholds não foram revisados para carga real.
**Area:** `api/app/core/rate_limiter.py`
**Mitigation:** Revisar thresholds por endpoint crítico (login, registros).
**Status:** Needs Audit

## Medium

### RISK-007: Ausência de Testes no App Flutter
**Description:** Cobertura de testes no app Flutter não verificada.
**Area:** `app/`
**Mitigation:** Implementar testes de widget e integração para fluxos críticos.
**Status:** Technical Debt

### RISK-008: Storage de Imagens não Definido
**Description:** Imagens de exercícios estão em `api/assets/exercises/` (local). Em produção, CDN/object storage não definido.
**Area:** `api/assets/`
**Mitigation:** Definir estratégia de storage (S3, Cloudflare R2, etc.) antes de escalar.
**Status:** Open

### RISK-009: Gateway de Pagamento não Selecionado
**Description:** Módulo `premium/` existe mas integração de pagamento não implementada.
**Area:** `api/app/routers/premium.py`, `app/lib/features/premium/`
**Mitigation:** Selecionar provider e implementar com webhook handling seguro.
**Status:** Open

### RISK-011: Bootstrap de Schema Quebrado em Banco Vazio (RESOLVIDO)
**Description:** `ensure_runtime_schema()`/`init_db()` (`api/app/core/database.py`) chamam `SQLModel.metadata.create_all()`, mas `database.py` nunca importava `app.models` (nem `app/main.py` importa diretamente). `SQLModel.metadata` só era populado como **efeito colateral** de outros módulos importarem models individualmente — em produção isso "funcionava" porque `app.main` importa os routers, e cada router importa `UserModel`/`ExerciseModel`/etc. diretamente. Qualquer script que chamasse `ensure_runtime_schema()` isoladamente (sem subir a app inteira primeiro) rodava `create_all()` sobre um `SQLModel.metadata` vazio — falhando silenciosamente.

**Importante (achado ao validar o fix):** a cadeia pura do **Alembic nunca teve esse bug** — `alembic/env.py:13` já fazia `import app.models` explicitamente. `alembic upgrade head` rodado do zero contra um Postgres vazio funciona corretamente (validado em 2026-06-30: criou as 32 tabelas, aplicou as 12 migrations até `010_add_branding_assets`, sem qualquer workaround). O problema estava isolado em `database.py`/`ensure_runtime_schema()`, não na cadeia de migrations em si — a leitura inicial desta sessão (que sugeria editar a migration 001) estava incorreta.

**Fix aplicado:** adicionado `import app.models  # noqa: F401` ao topo de `api/app/core/database.py` (linha 13), garantindo que `SQLModel.metadata` esteja sempre completo antes de qualquer `create_all()`, independente de quem chama essas funções.

**Area:** `api/app/core/database.py`
**Mitigation:** Aplicada e validada — `alembic upgrade head` roda do zero com sucesso após o fix. `make test` (14 testes) passa sem regressão.
**Status:** Resolvido em 2026-06-30. Migration `010_add_branding_assets.py` agora aplica corretamente.
**Histórico:** Descoberto ao tentar rodar `alembic upgrade head` pela primeira vez contra um Postgres de dev limpo (sem o fix, falhava por outro motivo aparente — FK de `gym_memberships` para `users` inexistente — que era sintoma, não causa). Causa raiz real (import ausente) identificada por leitura de código e confirmada empiricamente rodando a migration antes/depois do fix.

## Low

### RISK-010: Versionamento de API
**Description:** API versão única `/api/v1/`. Breaking changes futuros requerem estratégia de versionamento.
**Area:** `api/app/main.py`
**Mitigation:** Planejar estratégia de versionamento antes de clientes externos.
**Status:** Watch

## Security Risks
- Ver RISK-001 (tenant leakage), RISK-002 (JWT secret), RISK-005 (CORS)
- SQL Injection: Mitigado por SQLModel/SQLAlchemy ORM
- XSS: Mitigado por React (escaping automático) + HTTP-only cookies
- CSRF: Implementado via `X-CSRF-Token` header

## Architecture Risks
- Ver RISK-003 (conflito .codex)
- Multi-tenant via `gym_id` é simples mas requer disciplina total na codebase

## Operational Risks
- Sem monitoramento/alertas configurados (TBD)
- Backup de banco documentado (`make db-backup`) mas não automatizado

## Data Risks
- RISK-001 (tenant leakage) — mais crítico
- Soft delete não implementado em todos os modelos (hard delete pode ser irreversível)

## Dependency Risks
- `bcrypt<4.2` — restrição de versão documentada no `pyproject.toml`, monitorar atualizações
- Dependências do dashboard podem ter vulnerabilidades — executar `npm audit` periodicamente
