# CODEX.md

> Context file for OpenAI Codex and compatible agents.
> Read AGENTS.md first for full project context.

---

## Project Context

IronLog is a multi-tenant fitness tracking SaaS with three sub-projects:

- **`api/`** — Python 3.12 + FastAPI REST API, PostgreSQL, Redis, Alembic
- **`dashboard/`** — React 18 + TypeScript + Vite admin dashboard
- **`app/`** — Flutter mobile application

Key architectural constraints:
- Multi-tenant isolation via `api/app/core/tenant.py`
- JWT auth with HTTP-only cookies + CSRF tokens
- RBAC permission system (roles seeded via `make db-seed-permissions`)
- Alembic migrations — **never edit existing migration files**
- White-label support per tenant (branding, custom domains)

---

## Codex Operating Rules

1. Read full file context before generating changes.
2. Match existing code style, naming, and patterns exactly.
3. Never generate code that exposes secrets or skips auth checks.
4. Never generate `DROP TABLE`, `DELETE FROM` without a `WHERE` clause, or `alembic downgrade base` in production contexts.
5. Always generate Pydantic schemas alongside new API models.
6. Always generate tests for new business logic.
7. Always use async/await for database operations (SQLModel + asyncpg).
8. Respect tenant isolation — queries must be scoped to `gym_id` or `tenant_id`.
9. Follow FastAPI dependency injection patterns (see `api/app/core/dependencies.py`).
10. Follow existing router patterns — one router per domain, prefix `/api/v1/`.

---

## Implementation Style

### Python / FastAPI
- Async first: `async def` for all route handlers and DB operations
- Pydantic v2 models for request/response schemas
- SQLModel for ORM models (combines SQLAlchemy + Pydantic)
- Dependency injection via `Depends()` for auth, DB session, tenant
- Router-level error handling, use `HTTPException` with appropriate status codes
- Rate limiting via `@limiter.limit()` decorator from `slowapi`
- Logging via `api/app/core/logger.py` — structured logs only
- Avoid print statements in production code

### React / TypeScript
- TanStack Query for all server state (no useState for remote data)
- Zustand for client state
- Zod schemas for form validation with react-hook-form + @hookform/resolvers
- TailwindCSS utility classes — no custom CSS unless absolutely necessary
- Component files: PascalCase, one component per file
- Custom hooks: `use` prefix, colocated with feature

### Flutter / Dart
- Riverpod providers for all state
- go_router for navigation
- Freezed + json_serializable for data models
- Drift for local SQLite persistence
- Clean separation: data / domain / presentation layers

---

## Testing and Validation

### API
```bash
# From api/ with venv active
make test          # pytest -v tests/
make test-cov      # pytest --cov=app --cov-report=term-missing tests/
make lint          # ruff check app/
```

### Dashboard
```bash
# From dashboard/
npm run lint       # ESLint
npm run build      # TypeScript compile + Vite build
npm run test:e2e   # Playwright E2E
```

### Mobile
```bash
# From app/
flutter test       # Unit + widget tests
flutter analyze    # Static analysis
```

---

## PR Review Rules

- Every PR must have at least one test change or a comment explaining why tests are not needed.
- Security-sensitive changes (auth, permissions, CORS, input validation) require explicit review.
- Database migrations must include a rollback plan.
- No hardcoded secrets, IPs, or credentials.
- API breaking changes must be coordinated with frontend and mobile teams.

---

## Specs Usage

Before implementing a new feature:
1. Check `specs/features/` for an existing spec.
2. If missing, create one using `specs/template.spec.md`.
3. Validate scope and acceptance criteria before coding.
4. Link spec in PR description.

---

## Output Requirements

When generating code, provide:
1. The complete file or targeted diff (not pseudocode).
2. Any new dependencies required.
3. Test cases for the new logic.
4. Migration file if schema changes.
5. Summary of impacted files.
6. Any security considerations.
