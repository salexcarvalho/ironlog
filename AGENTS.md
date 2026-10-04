# AGENTS.md

> Universal agent context for the IronLog monorepo.
> Read this file before starting any task in this project.

---

## Project Overview

**Name:** IronLog
**Tagline:** Registre. Evolua. Supere-se.
**Objective:** Fitness tracking SaaS — registro de treinos de musculação com suporte a academias, white-label, ranking social, consultorias e marketplace.
**System Type:** Multi-tenant SaaS (B2B2C) com aplicativo mobile, dashboard administrativo e API REST.

### Main Stack
| Layer | Technology |
|-------|-----------|
| API | Python 3.12 + FastAPI + SQLModel + PostgreSQL + Redis + Celery |
| Dashboard (Web Admin) | React 18 + TypeScript + Vite + TailwindCSS + TanStack Query |
| Mobile App | Flutter (Dart) + Riverpod + go_router + Drift (SQLite local) |
| Auth | JWT + HTTP-only cookies + CSRF + RBAC |
| Migrations | Alembic |
| Cache/Queue | Redis + Celery |

### Secondary Stack
- Pydantic v2, slowapi (rate limiting), python-jose, passlib/bcrypt
- Zustand, Zod, react-hook-form, react-router-dom v6, Recharts
- Playwright (E2E), pytest (backend tests), flutter test

### Identified Modules

**API Routers:** admin, ai, auth, branding, consultations, exercises, health, management, marketplace, premium, referrals, social, sync, users, whitelabel

**API Models:** auth, consultation, exercise, gym, management, marketplace, password_reset, privacy, profile, referral, social, social_ranking, sync, user, user_level, whitelabel, workout

**Dashboard modules:** agenda, audit, auth, branding, compliance-ops, consultations, data-quality, exercises, gamification, marketplace, members, metrics, moderation, muscle-groups, noshow, overview, permissions, preferences, premium, privacy, ranking, referrals, settings, social-ops, templates

**App features:** auth, community, consultations, evolution, gamification, history, home, marketplace, onboarding, premium, profile, referrals, whitelabel, workouts

### General Structure
```
ironlog/
├── api/          Python FastAPI backend (monolith modular)
├── app/          Flutter mobile application
├── dashboard/    React admin dashboard
└── docs/         Technical documentation
```

### Critical Areas
- Auth & JWT cookie flow (access + refresh + CSRF)
- Multi-tenant isolation (`tenant.py` core middleware)
- RBAC permission system (seed_permissions)
- Alembic migrations (irreversible schema changes)
- White-label branding per tenant
- Workout recording core flow
- Social ranking computation

---

## Universal Agent Rules

1. **Always analyze before modifying.** Read AGENTS.md + `.claude/context/context.md` before any task.
2. **Never delete files** without explicit human confirmation.
3. **Never expose secrets.** Do not copy .env values, tokens, passwords, or keys into any document.
4. **Never modify production code** without understanding full impact.
5. **Always validate real commands.** Check Makefile and package.json before suggesting commands.
6. **Always preserve existing patterns.** Match code style, naming, and architecture conventions.
7. **Always record relevant decisions** in `.claude/context/decisions.md`.
8. **Always suggest tests** when changing logic.
9. **Always evaluate security** on endpoints, inputs, auth, and permissions.
10. **Always assess impact** on database, API contract, frontend, and deployment.
11. **Never run destructive commands** (db-reset, rm -rf, drop table) without explicit confirmation.
12. **Never commit secrets** or disable security checks to pass builds.
13. **Preserve multi-tenant isolation** — changes to core/tenant.py require architecture review.
14. **Migrations are irreversible** in production — always plan rollback.

---

## How to Navigate This Project

```
api/app/core/       → Config, database, auth, middleware, rate limiting
api/app/models/     → SQLModel ORM models
api/app/routers/    → FastAPI routers (one per domain)
api/app/services/   → Business logic (if present)
api/alembic/versions/ → Database migrations
dashboard/src/modules/ → Feature modules (one per domain)
dashboard/src/shared/  → Shared components, utils, hooks
app/lib/features/   → Flutter feature modules
app/lib/core/       → Flutter core (routing, DI, theme)
.claude/context/    → Shared AI context (neutral, all agents)
.claude/agents/     → Specialized agent definitions
.claude/            → Claude Code context layer (rules, persona, workflows, commands — see .claude/CLAUDE.md)
specs/              → Feature specifications
```

---

## Allowed Changes

- Adding new API routes inside existing routers
- Adding new Flutter screens inside existing feature modules
- Adding new dashboard components inside existing modules
- Adding tests
- Updating documentation
- Adding new Alembic migrations (never editing existing ones)
- Adding seeds (idempotent)
- Updating dependencies with non-breaking semver bumps

---

## Restricted Changes (Require Review)

- `api/app/core/` — Any core module change
- `api/app/core/tenant.py` — Multi-tenant isolation
- `api/app/core/config.py` — Settings and env vars
- `api/alembic/versions/` — Never edit existing migrations
- `api/app/routers/auth.py` — Auth flow is security-critical
- `dashboard/src/infra/` — API client, auth state
- `app/lib/core/` — Flutter core DI and routing
- Any `.env` file
- docker-compose files in production

---

## Common Commands

### API (from `api/` directory with venv active)
```bash
# Infrastructure
make infra              # Start PostgreSQL + Redis (Docker)
make down-infra         # Stop infrastructure

# Development
make run                # Start API at http://localhost:9500
make dev                # Alias for run

# Testing
make test               # Run pytest
make test-cov           # Run pytest with coverage report

# Quality
make lint               # ruff check app/
make format             # ruff format app/

# Database
make db-migrate         # alembic upgrade head
make db-migrate-down    # alembic downgrade -1
make db-reset           # ⚠️ Drop + recreate (DEV only)
make db-seed-permissions # Seed RBAC (idempotent)
make db-shell           # PostgreSQL shell

# Utilities
make swagger            # Open Swagger UI
make ps                 # Show containers
```

### Dashboard (from `dashboard/` directory)
```bash
npm run dev             # Start dev server
npm run build           # tsc + vite build
npm run lint            # eslint
npm run test:e2e        # Playwright E2E tests
npm run test:e2e:headed # Playwright E2E with browser visible
```

### Mobile App (from `app/` directory)
```bash
flutter run             # Run on connected device/emulator
flutter test            # Run unit and widget tests
flutter build apk       # Build Android APK
flutter build ios       # Build iOS (requires macOS)
```

---

## Workflow

```
1. Understand  → Read AGENTS.md, .claude/context/context.md, relevant spec
2. Plan        → Identify files to change, assess impact
3. Implement   → Small, traceable, testable changes
4. Validate    → Run tests, lint, build
5. Document    → Update relevant docs and decision log
6. Report      → Register result in results/ if significant
```

---

## Required Final Checklist

Before marking any task complete:

- [ ] Code analyzed and understood
- [ ] Impact on API, DB, frontend, and deploy assessed
- [ ] Tests considered or written
- [ ] Security reviewed (auth, inputs, permissions)
- [ ] Documentation updated if needed
- [ ] No secrets exposed in any file
- [ ] No critical files deleted
- [ ] No existing migrations modified
- [ ] Multi-tenant isolation preserved
- [ ] Result documented if significant
