# IronLog Architecture

## Visão Geral

IronLog é um monorepo contendo três workspaces isolados:

```
┌──────────────────────────────────────┐
│     IronLog (Monorepo)               │
├──────────────────────────────────────┤
│                                      │
│  📱 App (Flutter)  ────┐             │
│                        │             │
│  🔌 API (FastAPI) ─────┤─ Unificado  │
│                        │  Git Flow   │
│  🖥️  Dashboard (React)──┘             │
│                                      │
└──────────────────────────────────────┘
```

---

## Arquitetura de Alto Nível

```
┌─────────────────────────────────────────────────────────────┐
│                      CLIENTE MOBILE                         │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Flutter App (Dart)                                  │  │
│  │  - Clean Architecture                               │  │
│  │  - Riverpod State Management                         │  │
│  │  - Drift SQLite (Offline First)                      │  │
│  │  - 13 Features: Auth, Workouts, Premium, etc        │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
              ↓ HTTP (JWT Bearer + Cloud Sync)  ↑
┌─────────────────────────────────────────────────────────────┐
│                      BACKEND API                            │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  FastAPI (Python 3.12)                               │  │
│  │  - Async + SQLAlchemy 2.0 ORM                        │  │
│  │  - PostgreSQL 16 (ACID, JSONB, pgvector)            │  │
│  │  - Redis 7 (Cache, Tasks)                           │  │
│  │  - MinIO (S3-compatible storage)                     │  │
│  │  - 12+ Routers, 18 Models                           │  │
│  │  - Multi-tenant (gym_id isolation)                  │  │
│  │  - Alembic Migrations                               │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
              ↓ HTTP (httpOnly Cookies + CSRF)  ↑
┌─────────────────────────────────────────────────────────────┐
│                   WEB DASHBOARD                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  React 18 (TypeScript)                               │  │
│  │  - Vite 6 (Fast builds)                              │  │
│  │  - React Query (Data fetching)                       │  │
│  │  - TailwindCSS 3.4 (Styling)                         │  │
│  │  - 25 Modules (Overview, Members, Premium, etc)     │  │
│  │  - Playwright E2E Tests                              │  │
│  │  - Nginx (Production serving)                        │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## Estrutura de Diretórios

```
IronLog/
├── app/                    # 📱 Flutter Mobile App (Workspace)
│   ├── lib/
│   │   ├── core/           # Compartilhado (theme, config, services)
│   │   ├── features/       # 13 features (auth, workouts, etc)
│   │   └── shared/         # DI, routing, database
│   ├── test/
│   ├── pubspec.yaml        # Versão: 1.0.0+1
│   └── ARCHITECTURE.md
│
├── api/                    # 🔌 FastAPI Backend (Workspace)
│   ├── app/
│   │   ├── core/           # Config, DB, auth, middleware
│   │   ├── routers/        # 12+ endpoints
│   │   ├── models/         # 18 Pydantic/SQLModel
│   │   └── main.py         # FastAPI app
│   ├── tests/
│   ├── alembic/            # Database migrations
│   ├── Dockerfile          # Multi-stage build
│   ├── pyproject.toml      # Versão: 0.1.0
│   └── ARCHITECTURE.md
│
├── dashboard/              # 🖥️ React Dashboard (Workspace)
│   ├── src/
│   │   ├── app/            # Entry point
│   │   ├── modules/        # 25 modules
│   │   ├── shared/         # Components, hooks, services
│   │   └── infra/          # Routing, auth, API
│   ├── tests/
│   ├── Dockerfile          # Nginx + React
│   ├── package.json        # Versão: 0.1.0
│   ├── vite.config.ts      # Build config
│   ├── playwright.config.ts # E2E tests
│   └── ARCHITECTURE.md
│
├── docs/                   # 📚 Documentação Centralizada
│   ├── ARCHITECTURE.md     # Este arquivo
│   ├── API.md              # Endpoints, auth, models
│   ├── DATABASE.md         # Schema, migrations
│   ├── DEPLOYMENT.md       # Deploy procedures
│   ├── SECURITY.md         # Auth, CSRF, LGPD
│   ├── TESTING.md          # Test strategies
│   ├── DEVOPS.md           # CI/CD, Docker
│   └── TROUBLESHOOTING.md
│
├── .github/workflows/      # CI/CD Consolidada
│   ├── ci-api.yml
│   ├── ci-app.yml
│   ├── ci-dashboard.yml
│   ├── deploy-staging.yml
│   └── deploy-production.yml
│
├── docker-compose.yml      # Orquestração local (PostgreSQL, Redis, MinIO, API, Dashboard)
├── Makefile                # Atalhos globais (make install, make dev, etc)
├── .gitignore              # Unificado para todos os 3 workspaces
├── WORKFLOW.md             # GitFlow, branches, releases
├── CONTRIBUTING.md         # Guia de contribuição
├── ARCHITECTURE.md         # Este arquivo (root reference)
├── README.md               # Overview
└── PROJECT.md              # Status, roadmap

```

---

## Fluxo de Dados

### Auth Flow

```
Cliente (App/Dashboard)
    ↓
POST /api/v1/auth/login
    ↓ (username + password)
API (FastAPI)
    ├─ Valida credenciais
    ├─ Gera JWT token
    ├─ Set httpOnly cookie (dashboard)
    └─ Return token (app)
    ↓
Cliente
    └─ Store JWT Bearer (app)
    └─ Store httpOnly cookie (dashboard)
```

### Cloud Sync Flow (App)

```
App (offline changes)
    ↓ (periodically)
Check sync_pending
    ↓
POST /api/v1/sync/resolve
    ↓ (com mudanças locais + hash)
API
    ├─ Resolva conflitos
    ├─ Update PostgreSQL
    ├─ Return resolved data
    └─ Return new sync_hash
    ↓
App
    ├─ Update Drift SQLite
    └─ Mark as synced
```

### Multi-Tenancy

```
Request (App/Dashboard)
    ├─ JWT token com gym_id
    ├─ Cookie com gym_id
    ↓
API Middleware
    ├─ Decodifica gym_id do JWT
    ├─ Valida permissões do usuário
    └─ Injetar gym_id em todas as queries
    ↓
Database
    ├─ WHERE gym_id = :gym_id
    └─ Isolamento garantido
```

---

## Decisões Arquiteturais

| Aspecto | Decisão | Razão |
|---------|---------|-------|
| **Monorepo** | Git unificado | Histórico compartilhado, fácil atualização |
| **Workspaces** | app/, api/, dashboard/ | Isolamento de builds, CI/CD paralelo |
| **Versionamento** | Independente por projeto | Ciclos de release diferentes |
| **GitFlow** | feature/fix/hotfix/release | Estável, escalável, comunidade forte |
| **Auth** | JWT Bearer (app) + httpOnly (dashboard) | Segurança, CSRF protection |
| **Database** | PostgreSQL 16 | ACID, JSONB, type-safety, pgvector (IA) |
| **Cache** | Redis 7 | Performance, distributed sessions |
| **Storage** | MinIO S3 | Self-hosted, compatível com AWS |
| **Container** | Docker Compose | Local dev = production (parity) |
| **State Management** | Riverpod (app), React Query (dashboard) | Reatividade, type-safe |

---

## Dependências Entre Workspaces

```
API ← Ponto Central
  ├─ App (HTTP client + JWT)
  └─ Dashboard (HTTP client + httpOnly)

Não há dependência direta App ↔ Dashboard
(Comunicação via API apenas)
```

---

## CI/CD Pipeline

```
Push to GitHub
    ↓
Parallel Jobs:
    ├─ ci-api.yml       (lint → test → docker build)
    ├─ ci-app.yml       (analyze → test → build AAB/IPA)
    └─ ci-dashboard.yml (build → lint → E2E → docker build)
    ↓
All checks pass? → Merge allowed
    ↓
deploy-staging.yml  (Auto-deploy a staging)
    ↓
deploy-production.yml (Manual approval → Deploy prod)
```

---

## Performance & Scaling

### App
- Offline-first com Drift SQLite
- Lazy-loading de features
- Asset caching
- Code splitting (Flutter)

### API
- Async/await (asyncio)
- Connection pooling (SQLAlchemy)
- Redis caching (queries frequentes)
- Pagination obrigatória (5000+ items)

### Dashboard
- Code splitting (Vite)
- Lazy routes (React Router)
- Image optimization
- Service Worker (PWA optional)

---

## Security

- **JWT**: Tokens com expiração (15min access, 7d refresh)
- **CSRF**: Header `X-CSRF-Token` obrigatório em mutações (dashboard)
- **httpOnly Cookies**: Impossível acessar via JavaScript
- **HTTPS**: Obrigatório em produção
- **Tenant Isolation**: Todos os queries filtram por `gym_id`
- **Password**: bcrypt + salt
- **Rate Limiting**: Slowapi no FastAPI
- **LGPD Compliance**: Audit logs, data export, account deletion

---

## Próximas Etapas

1. ✅ Unificar repositórios em monorepo
2. ✅ Configurar CI/CD consolidada
3. ⏳ Documentação completa em `docs/`
4. ⏳ Performance benchmarks
5. ⏳ Disaster recovery plan
6. ⏳ Load testing (K6 ou Locust)

---

**Última atualização:** 2026-04-21
