# 🏋️ IronLog

> **Registre. Evolua. Supere-se.**

O aplicativo mais simples e rápido para registrar treinos de musculação. Sem burocracia, sem complicação. Abriu, registrou.

[![Phase 1](https://img.shields.io/badge/Phase%201-MVP%20Complete-success)](STATUS.md)
[![Phase 2](https://img.shields.io/badge/Phase%202-Retention%20Complete-success)](STATUS.md)
[![Phase 3](https://img.shields.io/badge/Phase%203-Premium%20Complete-success)](STATUS.md)
[![Phase 4](https://img.shields.io/badge/Phase%204-Growth%20Complete-success)](STATUS.md)
[![Phase 5](https://img.shields.io/badge/Phase%205-MicroSaaS%20Complete-success)](STATUS.md)
[![Hardening](https://img.shields.io/badge/API%20Hardening-P0--P2%20Complete-success)](STATUS.md)
[![Dashboard](https://img.shields.io/badge/Dashboard-S1--S11%20Complete-success)](DASHBOARD_UPDATE_PLAN.md)

---

## 📱 Visão Geral

| Componente | Tecnologia | Status | Docs |
|------------|-----------|--------|------|
| **App Mobile** | Flutter + Riverpod + Drift | ✅ Phase 1-5 completa | [app/README.md](app/README.md) |
| **API Backend** | FastAPI + PostgreSQL + Redis | ✅ Phase 1-5 + Hardening + Dashboard S1-S11 (código) | [api/README.md](api/README.md) |
| **Dashboard Web** | Vite + React + TypeScript (25 módulos) | ✅ S1-S11 completo (código) | [DASHBOARD_UPDATE_PLAN.md](DASHBOARD_UPDATE_PLAN.md) |
| **Docker** | Compose + Multi-stage (API + Dashboard separados) | ✅ Dev + Prod | [api/README.md](api/README.md#-docker) |

---

## 🏗️ Arquitetura

```
┌──────────────────────────────────────────────────────────┐
│                    IRONLOG ECOSYSTEM                      │
│                                                           │
│  ┌──────────────┐       ┌─────────────────────────────┐  │
│  │  Flutter App │──────▶│      FastAPI Backend        │  │
│  │  (Offline)   │  sync │  (PostgreSQL + Redis)       │  │
│  │              │◀──────│                             │  │
│  └──────────────┘       └──────────────┬──────────────┘  │
│                                        │                 │
│  ┌──────────────┐              ┌───────▼──────────────┐  │
│  │  SQLite DB   │              │   Dashboard Web      │  │
│  │  (Local)     │              │   (25 módulos)       │  │
│  └──────────────┘              └──────────────────────┘  │
└──────────────────────────────────────────────────────────┘
```

### App — Clean Architecture

```
PRESENTATION → DOMAIN ← DATA → INFRASTRUCTURE
    (UI)       (Pure)   (Repos)   (SQLite)
```

### API — Layered Architecture

```
Routers → Services → Models → Database
(FastAPI)  (Logic)  (SQLModel) (PostgreSQL)
```

---

## 🚀 Quick Start

### App Flutter

```bash
cd app
flutter pub get
dart run build_runner build --delete-conflicting-outputs
flutter run
```

### API + Docker

```bash
cd api
make dev              # Sobe API + Postgres + Redis + PgAdmin
make swagger          # Abre Swagger UI
make db-migrate       # Roda migrations
```

### Configuração do admin inicial

O seed cria um admin geral no startup da API. Defina em `api/.env` (modelo em `api/.env.example`):

```bash
SEED_DASHBOARD_ADMIN_EMAIL=admin@example.com   # troque pelo seu e-mail
SEED_DASHBOARD_ADMIN_PASSWORD=<senha-forte>    # obrigatório trocar em produção
```

### Admin Dashboard

```bash
# Via Swagger UI: http://localhost:8000/api/v1/docs
# Auth: Authorization: Bearer <ADMIN_SECRET>
```

---

## 📚 Documentação

| Documento | Descrição |
|-----------|-----------|
| [📋 PRD](PDR.md) | Product Requirements Document |
| [📱 APP Plan](APP_PLAN.md) | App completo: telas, stack, features |
| [🔌 API Plan](API_PLAN.md) | Backend: endpoints, IA, scaling |
| [🏗️ Architecture](ARCHITECTURE.md) | Clean Architecture, patterns, ADRs |
| [📊 Status Tracker](STATUS.md) | Phase progress & metrics |
| [📋 GAP Analysis](GAP_ANALYSIS.md) | Planos vs Implementação |
| [🧭 Dashboard Plan](DASHBOARD_PLAN.md) | Plano mestre 90 dias (web gestão + LGPD) |
| [📐 Specs](SPECS.md) | Especificações técnicas detalhadas |
| [📱 App README](app/README.md) | Setup, estrutura, features do app |
| [🔌 API README](api/README.md) | Setup, endpoints, Docker, admin |
| [🗂️ Migration Notes](MIGRATION_NOTES.md) | Migração para monorepo (Abril 2026) |
| [🔀 Workflow](WORKFLOW.md) | GitFlow, branches, commits, releases |
| [🤝 Contributing](CONTRIBUTING.md) | Guia de contribuição |

---

## ✨ Features Implementadas

### App (35+ arquivos)

| Feature | Status | Arquivo |
|---------|--------|---------|
| Onboarding (3 steps) | ✅ | `onboarding_screen.dart` |
| Home Dashboard | ✅ | `home_screen.dart` + `home_viewmodel.dart` |
| Exercise Library (80) | ✅ | `exercise_library_screen.dart` + `exercise_repository_impl.dart` |
| Workout Templates CRUD | ✅ | `workout_templates_screen.dart` + `workout_template_repository_impl.dart` |
| Active Workout + Timer | ✅ | `active_workout_screen.dart` + `workout_session_repository_impl.dart` |
| Workout History | ✅ | `history_screen.dart` |
| Evolution Charts | ✅ | `evolution_screen.dart` |
| Profile + Edit | ✅ | `profile_screen.dart` + `user_profile_repository_impl.dart` |
| Achievements Screen | ✅ | `achievements_screen.dart` |
| Streaks + XP + Levels | ✅ | `gamification_repository_impl.dart` |
| kg/lbs Conversion | ✅ | `unit_conversion.dart` |
| Router Guard (onboarding) | ✅ | `app_router.dart` |

### API (28 arquivos)

| Feature | Status | Endpoint |
|---------|--------|----------|
| Register | ✅ | `POST /auth/register` |
| Login | ✅ | `POST /auth/login` |
| Refresh Token | ✅ | `POST /auth/refresh` |
| Logout | ✅ | `POST /auth/logout` |
| Forgot Password | ✅ | `POST /auth/forgot-password` |
| Reset Password | ✅ | `POST /auth/reset-password` |
| User Profile (CRUD) | ✅ | `GET/PATCH /users/me` |
| Avatar Upload | 🟡 Stub | `POST /users/me/avatar` |
| Exercise Library | ✅ | `GET/POST /exercises` |
| Muscle Groups | ✅ | `GET /exercises/muscle-groups` |
| Sync Push | ✅ | `POST /sync/push` |
| Sync Pull | ✅ | `GET /sync/pull` |
| Sync Resolve | 🟡 Parcial | `POST /sync/resolve` |
| Premium Status | ✅ | `GET /premium/status` |
| RevenueCat Webhook | ✅ | `POST /premium/webhook/revenuecat` |
| Premium Analytics | ✅ | `GET /analytics/*` |
| Admin: Users | ✅ | `GET/DELETE /admin/users` |
| Admin: Exercises | ✅ | `GET/POST/DELETE /admin/exercises` |
| Admin: Metrics | ✅ | `GET /admin/metrics` |
| Health Check | ✅ | `GET /health` |

---

## 🗄️ Database

### App (SQLite/Drift) — 11 tabelas

| Tabela | Registros | Descrição |
|--------|-----------|-----------|
| `user_profile` | 1 | Perfil do usuário |
| `muscle_groups` | 8 (seed) | Grupos musculares |
| `exercises` | 80 (seed) | Biblioteca de exercícios |
| `achievements` | 30 (seed) | Conquistas (catálogo expandido) |
| `workout_templates` | ∞ | Planos de treino |
| `workout_template_exercises` | ∞ | Exercícios por template |
| `workout_sessions` | ∞ | Treinos completados |
| `workout_session_exercises` | ∞ | Detalhes por exercício |
| `user_achievements` | ∞ | Conquistas desbloqueadas |
| `streaks` | 1 | Streak tracking |
| `user_levels` | 1 | XP e nível |

### API (PostgreSQL) — Core + Gestão/Compliance (25+ tabelas)

| Domínio/Tabela | Registros | Descrição |
|--------|-----------|-----------|
| `users`, `password_reset_tokens` | ∞ | Auth e segurança (`is_superuser` para superadmin) |
| `gyms`, `gym_memberships`, `permissions` | ∞ | Multi-tenant + RBAC |
| `muscle_groups`, `exercises` | 8/80 + ∞ | Catálogo + customizações (exercises tem campo `description`) |
| `workout_sessions`, `workout_session_exercises`, `sync_log` | ∞ | Treinos e sync |
| `workout_templates`, `workout_template_exercises`, `community_templates` | ∞ | Templates locais/comunidade |
| `consultations`, `consultation_messages`, `consultation_slots` | ∞ | Consultorias e agenda |
| `social_preferences`, `leaderboard_snapshots`, `content_reports` | ∞ | Ranking social + moderação |
| `privacy_requests`, `audit_logs` | ∞ | LGPD e auditoria |
| `gym_settings`, `gym_xp_rules`, `gym_achievements` | ∞ | Configuração operacional |
| `referral_codes`, `referral_claims`, `professional_profiles`, `gym_brandings` | ∞ | Marketplace/Referral/White-label |

---

## 🐳 Docker (API)

### Stack Completa

| Serviço | Porta | Descrição |
|---------|-------|-----------|
| `api` | 8000 | FastAPI application |
| `postgres` | 5432 | PostgreSQL 16 |
| `redis` | 6379 | Redis 7 |
| `minio` | 9000 / 9001 | MinIO (object storage: avatares, logos) |
| `pgadmin` | 5050 | PgAdmin 4 (dev) |
| `nginx` | 80/443 | Reverse proxy (prod) |

### Comandos

```bash
make dev          # Sobe tudo (dev)
make prod         # Sobe tudo (prod)
make test         # Ambiente de teste
make test-run     # Roda pytest
make db-migrate   # Alembic migrations
make db-shell     # Abre psql
make db-reset     # Reset completo
make clean        # Remove containers + volumes
make swagger      # Abre Swagger UI
```

---

## 🎮 Gamification

### XP System

| Ação | XP |
|------|-----|
| Completar treino | 50 |
| Treino > 45min | +10 |
| Treino > 60min | +25 |
| Streak 7 dias | +100 |
| Streak 30 dias | +500 |

### Level Titles

| Nível | Título |
|-------|--------|
| 1-5 | Iniciante |
| 6-10 | Soldado de Ferro |
| 11-20 | Guerreiro de Ferro |
| 21-30 | Cavaleiro de Ferro |
| 31+ | Lenda de Ferro |

---

## 🗺️ Roadmap

### Phase 1: MVP ✅ (Mês 1-2) — COMPLETA

- [x] App Flutter (Clean Architecture)
- [x] API FastAPI (Auth + Sync + Exercises)
- [x] Admin Dashboard
- [x] Docker + Makefile
- [x] Database seeding (80 exercises)
- [x] CI/CD (GitHub Actions)
- [x] Response Envelope + Error Codes

### Phase 2: Retention ✅ (Mês 3-4) — COMPLETA

- [x] Push notifications
- [x] Advanced charts (weekly volume)
- [x] Social sharing (workout, evolution, streak)
- [x] Onboarding tutorial
- [x] App Store launch prep
- [x] Exportar PDF
- [x] 30 conquistas totais
- [x] Filtros avançados (exercise, date range, muscle group)
- [x] AndroidManifest permissões
- [x] Info.plist permissões

### Phase 3: Premium + Cloud ✅ (Mês 5-6) — COMPLETA

- [x] RevenueCat SDK integration
- [x] Premium subscription flow em produção (escopo do projeto)
- [x] Cloud backup & sync (escopo da fase)
- [x] Advanced statistics screen + API
- [x] Multi-device sync (escopo da fase)
- [x] CSV export ilimitado para premium
- [x] Testes de premium e analytics

### Phase 4: Growth ✅ (Mês 7-12) — COMPLETA

- [x] Referral program (API + tela app)
- [x] Apple Health / Google Fit
- [x] Community features (base API + tela inicial no app)
- [x] Internationalization (base app + seletor de idioma PT/EN/ES)

### Phase 5: MicroSaaS ✅ (Mês 12-18) — COMPLETA

- [x] Professional marketplace (MVP: listagem + dashboard de perfil profissional)
- [x] Online consultations (MVP: contratos + chat + link de chamada + dashboard profissional)
- [x] AI progression suggestions (base app: AI Coach)
- [x] AI plateau detection (app + API analytics endpoint)
- [x] White-label for gyms (MVP: configuração por academia + resolução por slug)

### Trilha Atual: Dashboard & Compliance 🚧 (Go-live)

- [x] Plano mestre de execução em 90 dias documentado (`DASHBOARD_PLAN.md`)
- [x] Implementação base do dashboard web separado (`dashboard/`)
- [x] Backend management/social/privacy + RBAC multi-tenant + migrations
- [x] Auth híbrida (cookie/Bearer) + proteção CSRF para dashboard
- [x] Base de CI E2E do dashboard (Playwright workflow)
- [ ] Deploy (Docker + compose) e validação E2E em staging
- [ ] Piloto com 3-5 academias e aferição de KPIs

---

## 📈 Progresso por Fase

```
Phase 1: ████████████████████ 100% ✅ MVP Complete
Phase 2: ████████████████████ 100% ✅ Retention Complete
Phase 3: ████████████████████ 100% ✅ Premium Complete
Phase 4: ████████████████████ 100% ✅ Growth Complete
Phase 5: ████████████████████ 100% ✅ Complete
```

**Total:** 100% completo (5 fases do roadmap base)

**Trilha Dashboard & Compliance:** implementação concluída em código, com go-live ainda pendente.

Ver [STATUS.md](STATUS.md) para detalhes completos.

---

## 🧪 Testing

```bash
# App
cd app
flutter test                  # Todos os testes
flutter test test/unit/       # Unit tests
flutter test test/widget/     # Widget tests
flutter test --coverage       # Com coverage

# API
cd api
make test                     # Ambiente de teste
make test-run                 # Roda pytest
```

**Coverage targets:**
- Domain layer: > 90%
- Data layer: > 80%
- Overall: > 70%

---

## 📦 Arquivos do Projeto

| Componente | Arquivos | Descrição |
|------------|----------|-----------|
| **App Flutter** | 60+ | 7 features + core + shared + 9 services |
| **API Python** | 50+ | 16 routers + 19 models + core + infra + Docker |
| **Dashboard Web** | 25 módulos | 10 feature modules + shared + infra + config |
| **Docker** | 11 | Compose, Dockerfile, Makefile, scripts |
| **Docs** | 10 | PDR, APP_PLAN, API_PLAN, ARCHITECTURE, SPECS, STATUS, GAP_ANALYSIS, DASHBOARD_PLAN, DASHBOARD_UPDATE_PLAN, READMEs |
| **Total** | **200+** | **~40,000+ linhas de código** |

---

## ⚠️ Disclaimer

> **Este aplicativo não substitui orientação profissional.**
> Consulte um educador físico antes de iniciar qualquer atividade.

---

## 📄 Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).

---

<div align="center">

**IronLog** — *Registre. Evolua. Supere-se.*

Made with ❤️ for the fitness community

</div>
