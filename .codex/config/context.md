# IronLog — Codex Context

## Project Summary

IronLog is a multi-tenant B2B2C fitness SaaS for gym management and workout tracking.
Branch: `develop` (active dev) | Default: `main`

## Stack

| Layer | Technology |
|-------|-----------|
| API | Python 3.12, FastAPI, SQLModel, PostgreSQL (asyncpg), Redis, Celery, Alembic |
| Dashboard | React 18, TypeScript, Vite, TailwindCSS, TanStack Query, Zustand, Zod |
| Mobile | Flutter, Dart, Riverpod, go_router, Drift (SQLite) |
| Auth | JWT in HTTP-only cookies + CSRF token + RBAC |

## Critical Architecture Rules

1. **Tenant Isolation**: Every query MUST filter by `gym_id`
2. **Auth**: All protected endpoints use `Depends(get_current_user)`
3. **CSRF**: POST/PUT/DELETE/PATCH require `X-CSRF-Token` header
4. **Migrations**: Only create new files — never edit existing ones in `api/alembic/versions/`
5. **Secrets**: Never hardcode — always load from environment

## Key Files

- `.claude/context/context.md` — Full AI context
- `.claude/context/architecture.md` — Architecture details
- `.claude/context/conventions.md` — Code standards
- `.claude/context/risks.md` — Known risks
- `AGENTS.md` — Universal agent rules
- `api/app/core/tenant.py` — Multi-tenant isolation (restricted)
- `api/app/routers/auth.py` — Auth flow (restricted)

## Commands (verified)

```bash
# API (from api/ with venv active)
make dev        # Start API on port 9500
make test       # pytest
make lint       # ruff check
make db-migrate # alembic upgrade head

# Dashboard (from dashboard/)
npm run dev     # Start on port 5173
npm run test:e2e
npm run build

# Mobile (from app/)
flutter run
flutter test
```

## API Base URL (local)

`http://localhost:9500/api/v1`
Swagger: `http://localhost:9500/api/v1/docs`

## Cookie Names

- `ironlog_access_token` — JWT access token
- `ironlog_refresh_token` — JWT refresh token
- `ironlog_csrf_token` — CSRF token value
