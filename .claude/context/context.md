# Shared AI Context

> Contexto neutro compartilhado entre todos os agentes de IA.
> Leia este arquivo antes de modificar qualquer código.

## Project Summary
IronLog é um SaaS de fitness multi-tenant com três camadas:
- **API** (`api/`): Python/FastAPI, PostgreSQL, Redis
- **Dashboard** (`dashboard/`): React/TypeScript/Vite
- **Mobile** (`app/`): Flutter/Dart

## Important Rules
1. **Tenant isolation é inviolável.** Toda query de dados de usuário deve incluir `gym_id`.
2. **Migrations são irreversíveis** em produção. Sempre planejar `alembic downgrade`.
3. **Nunca expor secrets.** Valores de `.env` jamais entram em documentação ou código.
4. **Auth é security-critical.** Qualquer mudança em `api/app/routers/auth.py` ou `api/app/core/` exige revisão.
5. **Preservar padrões.** Novos arquivos devem seguir convenções de `.claude/context/conventions.md`.
6. **CLAUDE.md existente** contém instruções RTK — não sobrescrever, apenas complementar.

## Known Constraints
- Python venv deve estar ativo para executar comandos do Makefile da API
- `.codex` é um arquivo vazio na raiz — conflito com diretório `.codex/` (ver risks.md)
- Dashboard não tem testes unitários — apenas Playwright E2E
- App Flutter não tem cobertura de testes verificada

## Known Risks
- Queries sem escopo de `gym_id` vazam dados entre tenants (CRÍTICO)
- JWT secret em produção deve ser strong random string (não o placeholder do .env.example)
- CORS em produção deve ser restritivo
- Rate limiting configurado mas thresholds não auditados

## Current Architecture
Ver `.claude/context/architecture.md` para detalhes completos.

Resumo:
```
Request → FastAPI → Tenant middleware → Router → DB (PostgreSQL)
                                              → Cache (Redis)
                                              → Queue (Celery)
```

## Main Commands

### API (de `api/` com venv ativo)
```bash
make infra          # Sobe PostgreSQL + Redis
make dev            # API em http://localhost:9500
make test           # pytest
make lint           # ruff check
make format         # ruff format
make db-migrate     # alembic upgrade head
make down-infra     # Para containers
```

### Dashboard (de `dashboard/`)
```bash
npm run dev         # Dev server
npm run build       # Build produção
npm run lint        # ESLint
npm run test:e2e    # Playwright
```

### Mobile (de `app/`)
```bash
flutter run         # Rodar no device
flutter test        # Testes
flutter analyze     # Análise estática
```

## Testing Commands
- API: `make test` ou `make test-cov`
- Dashboard: `npm run test:e2e`
- Mobile: `flutter test`

## Deployment Notes
- Docker Compose para produção: `api/docker-compose.production.yml`
- Dashboard via Nginx: `dashboard/nginx.conf`
- Migrations devem rodar antes do app: `make db-migrate`
- Verificar `.env` de produção antes de deploy

## Do Not Change Without Review
- `api/app/core/tenant.py` — isolamento multi-tenant
- `api/app/core/config.py` — configurações e secrets
- `api/app/routers/auth.py` — fluxo de autenticação
- `api/alembic/versions/` — nunca editar migrations existentes
- `api/docker-compose.production.yml` — infraestrutura de produção
- `dashboard/src/infra/` — cliente HTTP e auth state

## Last Updated
2025-05-15
