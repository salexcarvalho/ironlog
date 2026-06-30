# Architecture

## Overview
IronLog é um monorepo com três sub-projetos independentes que se comunicam via API REST:

```
ironlog/
├── api/        → FastAPI backend (Python)
├── app/        → Flutter mobile (Dart)
└── dashboard/  → React admin (TypeScript)
```

## Layers

### API (api/)
```
api/app/
├── core/       → Infraestrutura: config, DB, auth, middleware, rate limit, CSRF
│   ├── config.py          → Pydantic Settings (lê .env)
│   ├── database.py        → AsyncEngine, sessão, init_db
│   ├── tenant.py          → Middleware de isolamento multi-tenant
│   ├── dependencies.py    → Dependências FastAPI (get_session, get_current_user)
│   ├── middleware.py      → ResponseEnvelopeMiddleware
│   ├── rate_limiter.py    → slowapi limiter
│   ├── csrf.py            → CSRF token generation e validation
│   └── observability.py  → Métricas e logging estruturado
├── models/     → SQLModel ORM models (tabelas do banco)
├── routers/    → FastAPI routers, um por domínio
└── scripts/    → Scripts administrativos
```

### Dashboard (dashboard/src/)
```
dashboard/src/
├── app/        → App shell, router, providers
├── infra/      → Cliente HTTP (axios), interceptors, auth state
├── modules/    → Feature modules (um por domínio)
│   └── [module]/
│       ├── components/
│       ├── hooks/
│       ├── pages/
│       └── types.ts
└── shared/     → Componentes, utils e hooks compartilhados
```

### Mobile App (app/lib/)
```
app/lib/
├── core/       → DI (Riverpod), routing (go_router), theme, services
└── features/   → Feature modules (um por domínio)
    └── [feature]/
        ├── data/       → Repositórios, datasources, models
        ├── domain/     → Entities, use cases
        └── presentation/ → Screens, widgets, providers
```

## Data Flow

```
Mobile App / Dashboard
        ↓ HTTPS + JWT cookie + CSRF header
    FastAPI Router
        ↓ Depends(get_current_user), Depends(get_db)
    Router Handler
        ↓ tenant-scoped query
    SQLModel + asyncpg → PostgreSQL
        ↓
    Redis (cache / sessions / Celery tasks)
```

## API Flow
1. Request hits FastAPI with `Authorization` cookie + `X-CSRF-Token` header
2. `ResponseEnvelopeMiddleware` wraps all responses
3. `get_current_user` dependency validates JWT and resolves user + gym (tenant)
4. Router handler executes business logic with tenant-scoped DB session
5. Response envelope: `{ data, meta, status }`

## Frontend Flow
1. Auth state stored in Zustand (dashboard) / Riverpod (app)
2. TanStack Query manages server state with automatic background refetch
3. Zod validates form inputs before submission
4. Axios interceptors handle 401 (token refresh) and CSRF header injection

## Database
- **Engine:** PostgreSQL (asyncpg driver for async, psycopg2 for Alembic sync)
- **ORM:** SQLModel (SQLAlchemy + Pydantic combined)
- **Migrations:** Alembic — files in `api/alembic/versions/`
- **Schema:** Multi-tenant with `gym_id` FK on user-facing tables
- **Indexes:** TBD — audit needed for performance-critical queries

## Authentication
- JWT tokens (access + refresh) stored in HTTP-only cookies
- CSRF tokens for state-changing requests
- Cookie names: `ironlog_access_token`, `ironlog_refresh_token`, `ironlog_csrf_token`
- CSRF header: `X-CSRF-Token`
- Token TTL: access=60min, refresh=30 days (configurable via .env)

## Authorization
- RBAC with roles: super_admin, gym_admin, trainer, member
- Permissions seeded via `make db-seed-permissions` (idempotent)
- FastAPI dependencies: `require_permission("resource:action")`

## External Integrations
- Google OAuth (client IDs via `GOOGLE_OAUTH_CLIENT_IDS`)
- TBD: Payment gateway (not yet implemented)
- TBD: Push notifications

## Background Jobs
- Celery + Redis for async tasks
- TBD: specific job definitions

## File Storage
- TBD — exercise images served from `api/assets/exercises/`

## Deployment Architecture
- Docker Compose for local development and production
- `api/docker-compose.yml` — dev infra (PostgreSQL + Redis)
- `api/docker-compose.production.yml` — production services
- Dashboard served via Nginx (`dashboard/nginx.conf`)

## Risks
- Multi-tenant isolation: any query missing `gym_id` scope leaks data
- Alembic migrations: irreversible in production
- JWT secret rotation: requires invalidating all active sessions
- CORS configuration: must be restrictive in production

## Open Questions
- Payment gateway selection (TBD)
- Push notification provider (TBD)
- CDN/Object storage for user-uploaded images (TBD)
- Analytics/observability platform (TBD)
