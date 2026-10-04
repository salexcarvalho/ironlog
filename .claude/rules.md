# Regras Fixas — IronLog

> Extraído e consolidado de [`AGENTS.md`](../AGENTS.md) (Universal Agent Rules) e [`context/conventions.md`](context/conventions.md). Em caso de conflito, `AGENTS.md` é a fonte de verdade (é cross-tool).

## O que NÃO pode ser alterado sem confirmação explícita

- Deletar arquivos
- Editar migrations existentes em `api/alembic/versions/` — apenas criar novas
- `api/app/core/tenant.py` — isolamento multi-tenant
- `api/app/core/config.py` — settings e env vars
- `api/app/routers/auth.py` — fluxo de autenticação
- Qualquer arquivo `.env`
- `docker-compose.yml` / `docker-compose.production.yml` em produção
- `dashboard/src/infra/` — cliente API e auth state
- `app/lib/core/` — DI e routing do Flutter

Ver detalhamento de severidade em [permissions.md](permissions.md).

## Padrões obrigatórios

- **Multi-tenant isolation é inviolável.** Toda query de dado de usuário deve incluir `gym_id`. Vazamento entre tenants é bug crítico (RISK-001 em [context/risks.md](context/risks.md)).
- Toda função de acesso a banco na API é `async def`.
- Validação de input via Pydantic (API) / Zod (dashboard) — nunca confiar em dado não validado.
- Response envelope da API: `{ data, meta, status }`. Nunca retornar 200 para erro.
- Nenhum endpoint de escrita sem CSRF token (`X-CSRF-Token`).
- Nenhuma chamada direta à API em componentes React — sempre via custom hook (TanStack Query).
- Nenhum widget Flutter acessa banco diretamente — sempre via repository.
- Migrations sempre com `upgrade()` e `downgrade()` implementados.

Lista completa de naming/style/error handling: [context/conventions.md](context/conventions.md).

## Limites técnicos

- `bcrypt<4.2` — restrição de versão fixada em `pyproject.toml`, não atualizar sem checar compatibilidade.
- Dashboard não tem testes unitários — apenas Playwright E2E (débito técnico conhecido, ver [context/risks.md](context/risks.md) RISK-004).
- Cobertura de testes do app Flutter não verificada (RISK-007).
- API versionada apenas em `/api/v1/` — sem estratégia de versionamento múltiplo ainda (RISK-010).

## Decisões arquiteturais que devem ser respeitadas

Lista completa em [context/decisions.md](context/decisions.md). Resumo das mais relevantes para qualquer mudança de código:

- FastAPI + SQLModel + asyncpg como stack de API (não trocar sem ADR).
- Multi-tenancy via `gym_id`, não schema-per-tenant nem database-per-tenant.
- JWT em cookies HTTP-only + CSRF, não localStorage.
- Riverpod como único state manager no Flutter (não introduzir BLoC/Provider/GetX).
- TanStack Query para todo estado servidor no dashboard (não Redux/Context).
- Clean Architecture no app: `Presentation → Domain ← Data → Infrastructure`. Domain nunca depende de Presentation/Data/Infrastructure.

## Commits e branches

- Conventional Commits: `type(scope): message` — tipos `feat|fix|chore|docs|refactor|test|perf|ci`, escopos `api|dashboard|app|infra|db`.
- Branches: `main` (produção), `develop` (integração), `feature/`, `fix/`, `chore/`.
- Nunca force-push em `main` ou `develop`.
- Sem commits WIP em `main`/`develop`.

Detalhes em [context/conventions.md](context/conventions.md#commit-standards).
