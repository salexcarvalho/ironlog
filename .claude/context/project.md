# Project

## Name
IronLog

## Purpose
Aplicativo de registro de treinos de musculação com suporte a academias multi-tenant, ranking social, white-label, marketplace de consultorias e gamificação.

## System Type
Multi-tenant SaaS (B2B2C) — academias (B2B) que oferecem o app para seus alunos (B2C), com suporte a white-label e marketplace interno.

## Main Stack
- **Backend:** Python 3.12, FastAPI, SQLModel, PostgreSQL (asyncpg), Redis, Celery, Alembic
- **Dashboard:** React 18, TypeScript, Vite, TailwindCSS, TanStack Query, Zustand
- **Mobile:** Flutter (Dart), Riverpod, go_router, Drift (SQLite), Freezed

## Secondary Stack
- Pydantic v2, python-jose (JWT), passlib/bcrypt, slowapi (rate limit)
- Zod, react-hook-form, react-router-dom v6, Recharts, Playwright
- flutter_riverpod, go_router, json_serializable, drift

## Modules

### API
admin, ai, auth, branding, consultations, exercises, health, management, marketplace, premium, referrals, social, sync, users, whitelabel

### Dashboard
agenda, audit, auth, branding, compliance-ops, consultations, data-quality, exercises, gamification, marketplace, members, metrics, moderation, muscle-groups, noshow, overview, permissions, preferences, premium, privacy, ranking, referrals, settings, social-ops, templates

### Mobile App
auth, community, consultations, evolution, gamification, history, home, marketplace, onboarding, premium, profile, referrals, whitelabel, workouts

## Users or Actors
- **Super Admin:** Gerencia toda a plataforma
- **Gym Admin:** Gerencia academia e alunos (white-label)
- **Trainer:** Personal trainer, cria templates de treino
- **Member:** Aluno da academia, registra treinos
- **Unauthenticated:** Acesso apenas ao onboarding

## Business Context
SaaS de fitness que permite que academias ofereçam uma plataforma própria (white-label) para seus alunos. Inclui marketplace de consultorias, gamificação com rankings, evolução física e social.

## Technical Context
- API REST com prefixo `/api/v1/`
- Swagger UI disponível em `/api/v1/docs`
- Multi-tenant via `gym_id` em todas as queries
- Auth via JWT em HTTP-only cookies com CSRF tokens
- RBAC via tabela de permissões (seeded via Makefile)
- Migrations irreversíveis em produção — sempre planejar rollback

## Current Status
- Phase 1 (MVP): Complete
- Active development in `develop` branch
- Default branch: `main`

## Notes
- `.codex` é um arquivo vazio na raiz — conflito com diretório `.codex/` desejado (ver `.claude/context/risks.md`). **Atualização 2026-06-30:** resolvido — `.codex/` existe como diretório normalmente.
- CLAUDE.md existente contém instruções RTK — preservar
- README.md existente e completo — preservar
