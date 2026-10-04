# 🔌 IRONLOG — API PLAN

> **IronLog API** — Backend escalável com Python + FastAPI, IA integrada,
> sincronização em nuvem, autenticação e funcionalidades MicroSaaS.
>
> **Status:** ✅ Phase 1-5 Complete | ✅ Hardening P0-P2 | ✅ Dashboard S1-S11
> **Arquivos:** 50+ arquivos Python | **Última atualização:** 2026-04-10
>
> [📊 Ver STATUS.md para progresso detalhado](../product/STATUS.md)

---

## 📋 TABLE OF CONTENTS

1. [Overview](#1-overview)
2. [Architecture Decisions](#2-architecture-decisions)
3. [System Architecture](#3-system-architecture)
4. [API Design](#4-api-design)
5. [Endpoints — Phase 1 (Auth & Sync)](#5-endpoints--phase-1-auth--sync)
6. [Endpoints — Phase 2 (Premium & Analytics)](#6-endpoints--phase-2-premium--analytics)
7. [Endpoints — Phase 3 (Social & Community)](#7-endpoints--phase-3-social--community)
8. [Endpoints — Phase 4 (Marketplace & Professionals)](#8-endpoints--phase-4-marketplace--professionals)
9. [Endpoints — Phase 5 (AI & Intelligence)](#9-endpoints--phase-5-ai--intelligence)
10. [AI Engine Architecture](#10-ai-engine-architecture)
11. [Database Schema (Server)](#11-database-schema-server)
12. [Authentication & Authorization](#12-authentication--authorization)
13. [Rate Limiting & Throttling](#13-rate-limiting--throttling)
14. [Caching Strategy](#14-caching-strategy)
15. [File Storage](#15-file-storage)
16. [Real-time Communication](#16-real-time-communication)
17. [Background Jobs](#17-background-jobs)
18. [Monitoring & Observability](#18-monitoring--observability)
19. [Security](#19-security)
20. [Deployment & Infrastructure](#20-deployment--infrastructure)
21. [Scalability Plan](#21-scalability-plan)

---

## 1. OVERVIEW

### 1.1 Purpose

API RESTful em **Python + FastAPI** com **IA integrada** para:
- Autenticação e gerenciamento de usuários
- Sincronização de dados offline → cloud
- Backup e recuperação de dados
- **IA de progressão de carga** (sugestões inteligentes)
- **IA de detecção de platô** (alertas de estagnação)
- **IA de insights semanais** (análise inteligente de padrões)
- **IA de geração de treinos** (templates automáticos por objetivo)
- Marketplace de profissionais (futuro)

### 1.2 Design Principles

1. **Mobile-first** — Otimizada para consumo mobile (payloads mínimos)
2. **Stateless** — Cada request é independente
3. **Eventual consistency** — Aceita conflitos de sync, resolve depois
4. **AI-first** — IA integrada desde a Phase 1, não como afterthought
5. **API Versioning** — URL-based (`/api/v1/`)
6. **Backwards compatible** — Nunca quebra clients antigos

### 1.3 API Phases

| Phase | Timeline | Focus | Status |
|-------|----------|-------|--------|
| **Phase 1** | Month 3 | Auth + Sync + **AI Base** | ✅ Complete |
| **Phase 2** | Month 5 | Premium + Advanced Analytics | ✅ Complete |
| **Phase 3** | Month 8 | Social + Community | ✅ Complete |
| **Phase 4** | Month 10 | Marketplace + Professionals | ✅ Complete |
| **Phase 5** | Month 12 | **AI Gateway + Auto-training** | ✅ Complete (gateway) |
| **Dashboard** | Month 15 | Multi-tenant + RBAC + LGPD | ✅ S1-S11 Complete |

---

## 2. ARCHITECTURE DECISIONS

### 2.1 Stack Recommendation

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| **Runtime** | Python 3.12+ | IA nativa, async, tipagem moderna |
| **Framework** | FastAPI | Mais rápido framework Python, OpenAPI auto, async |
| **ORM** | SQLAlchemy 2.0 + SQLModel | Type-safe, migrations com Alembic |
| **Database** | PostgreSQL 16 | ACID, JSONB, full-text search, vetores (pgvector) |
| **Vector DB** | pgvector (extensão PG) | Embeddings para IA — sem infra extra |
| **Cache** | Redis 7 | Sessions, rate limiting, hot data |
| **Queue** | Celery + Redis | Background jobs, IA batch processing |
| **Auth** | JWT + Refresh Tokens | Stateless, mobile-friendly |
| **API Docs** | OpenAPI 3.0 (auto) | FastAPI gera automaticamente |
| **Validation** | Pydantic v2 | Runtime type checking, serialização |
| **Real-time** | WebSockets (FastAPI native) | Chat, live sync, IA streaming |
| **File Storage** | AWS S3 / Cloudflare R2 | Avatares, exports |
| **Search** | Meilisearch (future) | Busca de profissionais/treinos |

### 2.2 AI Stack (Implementado)

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **AI Gateway** | OpenRouter API | LLM para insights, sugestões de treino |
| **Embeddings** | OpenAI text-embedding-3-small + pgvector | Similaridade de treinos |
| **Feature Store** | PostgreSQL | Features de ML em tempo real |
| **LLM** | GPT-4o-mini / Claude Haiku | AI Coach, insights semanais |

**Nota:** A pipeline ML completa (scikit-learn, XGBoost, PyTorch, Celery workers, MLflow) está no backlog pós-V1. O que existe hoje é um gateway HTTP para LLMs via OpenRouter, implementado em `ai.py` (309 linhas).

### 2.3 Why Python + FastAPI?

| Aspect | Python + FastAPI | Node.js + Fastify |
|--------|-----------------|-------------------|
| **IA/ML Nativo** | ✅ Gateway LLM (OpenRouter) | ❌ Requer subprocess/ponte |
| **Performance I/O** | ✅ async/await (uvicorn) | ✅ event loop |
| **Type Safety** | ✅ Pydantic v2 + mypy | ✅ TypeScript |
| **Dev Speed** | ✅ Rápido, sintaxe limpa | ✅ Rápido |
| **OpenAPI Auto** | ✅ Gerada automaticamente | ⚠️ Precisa configurar |
| **Ecossistema Mobile** | ✅ Via SDKs padrão | ✅ Mais pacotes |
| **Custo IA** | ✅ Zero overhead (mesmo runtime) | ❌ API call extra |
| **Escalabilidade** | ✅ Workers + async | ✅ Workers + cluster |

**Decisão:** Python + FastAPI como API principal. IA integrada desde day 1.

---

## 3. SYSTEM ARCHITECTURE

### 3.1 High-Level Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                          CLIENTS                                  │
│  iOS App  ·  Android App  ·  Web Dashboard  ·  Professional Portal│
└──────────────────────────┬───────────────────────────────────────┘
                           │ HTTPS
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                     CDN / Load Balancer                           │
│  Cloudflare (WAF, DDoS, SSL termination, caching)                │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                      API GATEWAY                                  │
│  Rate limiting · Request validation · Routing · Auth middleware  │
└───────────────┬───────────┬───────────┬──────────────────────────┘
                │           │           │
     ┌──────────▼┐   ┌──────▼────┐  ┌───▼───────────┐
     │ API Server│   │API Server │  │ API Server    │
     │ (Python)  │   │ (Python)  │  │ (Python)      │
     │ FastAPI   │   │ FastAPI   │  │ FastAPI       │
     └─────┬─────┘   └─────┬─────┘  └──────┬────────┘
           │               │               │
           └───────────────┼───────────────┘
                           │
           ┌───────────────┼───────────────┐
           ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────────┐
│  PostgreSQL  │ │    Redis     │ │  S3 / R2         │
│  (Primary)   │ │  (Cache +    │ │  (Files +        │
│  + pgvector  │ │   Queue)     │ │   Exports)       │
└──────────────┘ └──────┬───────┘ └──────────────────┘
                        │
                        ▼
               ┌──────────────────┐
               │  Celery Workers  │
               │  (AI + Jobs)     │
               │                  │
               │  ┌─ Progression  │
               │  ┌─ Plateau      │
               │  ┌─ Insights     │
               │  ┌─ Export gen   │
               └──────────────────┘
```

### 3.2 Internal Architecture (Per Server)

```
┌──────────────────────────────────────────────────────────────┐
│                     FASTAPI APPLICATION                        │
├──────────────────────────────────────────────────────────────┤
│  Middleware:                                                  │
│  ├── CORS                                                     │
│  ├── Rate limiting (slowapi)                                  │
│  ├── JWT auth                                                 │
│  ├── Request logging                                          │
│  └── Error handling                                           │
├──────────────────────────────────────────────────────────────┤
│  Routers (Feature-based):                                     │
│  ├── auth/            → Login, register, refresh              │
│  ├── users/           → Profile, settings                     │
│  ├── exercises/       → Library, muscle groups, CRUD          │
│  ├── sync/            → Push, pull, resolve                   │
│  ├── admin/           → User/exercise management              │
│  ├── premium/         → Subscriptions, analytics, plateau     │
│  ├── social/          → Feed, follows, likes, community       │
│  ├── referrals/       → Code generation, redeem               │
│  ├── marketplace/     → Professionals, contracts              │
│  ├── consultations/   → Chat, video calls                     │
│  ├── whitelabel/      → Gym branding config                   │
│  ├── ai/              → LLM gateway (OpenRouter)              │
│  └── management/      → Dashboard S1-S11 (exercises,         │
│  │                      templates, gamification, permissions, │
│  │                      privacy, leaderboard, moderation,     │
│  │                      whitelabel, referrals, premium,       │
│  │                      settings, metrics, consultations)     │
├──────────────────────────────────────────────────────────────┤
│  Infrastructure:                                              │
│  ├── database.py      → SQLAlchemy + async engine             │
│  ├── tenant.py        → Multi-tenant RBAC middleware          │
│  ├── rate_limiter.py  → SlowAPI limiter                       │
│  ├── middleware.py    → Response envelope                     │
│  ├── pagination.py    → Cursor-based pagination               │
│  ├── errors.py        → Standardized error codes              │
│  └── logger.py        → Structured JSON logging               │
└──────────────────────────────────────────────────────────────┘
```

---

## 4. API DESIGN

### 4.1 Conventions

```
Base URL:     https://api.ironlog.app/api/v1
Content-Type: application/json
Auth:         Bearer JWT (Authorization header)
Pagination:   Cursor-based (after/before)
Versioning:   URL-based (/v1/, /v2/)
Date Format:  ISO 8601 (2026-04-06T14:30:00Z)
```

### 4.2 Standard Response Format

```json
{
  "success": true,
  "data": { },
  "meta": {
    "requestId": "req_abc123",
    "timestamp": "2026-04-06T14:30:00Z"
  }
}
```

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request body",
    "details": [
      { "field": "name", "message": "Name is required" }
    ],
    "requestId": "req_abc123",
    "timestamp": "2026-04-06T14:30:00Z"
  }
}
```

### 4.3 Pagination

```json
{
  "data": [ ],
  "pagination": {
    "hasNextPage": true,
    "hasPreviousPage": false,
    "cursor": "eyJpZCI6MTAwfQ==",
    "limit": 20
  }
}
```

### 4.4 Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `AUTH_REQUIRED` | 401 | Missing or invalid token |
| `TOKEN_EXPIRED` | 401 | JWT expired, use refresh token |
| `INSUFFICIENT_PERMISSIONS` | 403 | User lacks permission |
| `NOT_FOUND` | 404 | Resource not found |
| `VALIDATION_ERROR` | 422 | Invalid request body |
| `RATE_LIMITED` | 429 | Too many requests |
| `SYNC_CONFLICT` | 409 | Concurrent modification |
| `INTERNAL_ERROR` | 500 | Unexpected server error |
| `PREMIUM_REQUIRED` | 402 | Feature requires Premium |

---

## 5. ENDPOINTS — PHASE 1 (Auth & Sync) — ✅ COMPLETA

> **Status:** ✅ COMPLETA (2026-04-07)
> **Endpoints implementados:** 24
> **Routers:** auth, users, exercises, sync, admin, health

### 5.1 Authentication

#### `POST /api/v1/auth/register`

Create new user account.

**Request:**
```json
{
  "name": "João Silva",
  "email": "joao@email.com",
  "password": "securePassword123!",
  "device_id": "device-uuid-from-app"
}
```

**Response:** `201 Created`
```json
{
  "success": true,
  "data": {
    "user": {
      "id": "usr_abc123",
      "name": "João Silva",
      "email": "joao@email.com",
      "avatar_url": null,
      "weekly_goal": 4,
      "unit_system": "kg",
      "is_premium": false,
      "created_at": "2026-04-06T14:30:00Z"
    },
    "tokens": {
      "access_token": "eyJ...",
      "refresh_token": "eyJ...",
      "expires_in": 3600
    }
  }
}
```

---

#### `POST /api/v1/auth/login`

Authenticate user.

**Request:**
```json
{
  "email": "joao@email.com",
  "password": "securePassword123!",
  "device_id": "device-uuid-from-app"
}
```

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "user": { },
    "tokens": {
      "access_token": "eyJ...",
      "refresh_token": "eyJ...",
      "expires_in": 3600
    }
  }
}
```

---

#### `POST /api/v1/auth/refresh`

Refresh access token.

**Request:**
```json
{
  "refresh_token": "eyJ..."
}
```

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "expires_in": 3600
  }
}
```

---

#### `POST /api/v1/auth/logout`

Revoke tokens.

**Headers:** `Authorization: Bearer <token>`

**Response:** `204 No Content`

---

#### `POST /api/v1/auth/forgot-password`

Request password reset email.

**Request:**
```json
{
  "email": "joao@email.com"
}
```

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "message": "Password reset email sent"
  }
}
```

---

#### `POST /api/v1/auth/reset-password`

Reset password with token.

**Request:**
```json
{
  "token": "reset-token-from-email",
  "new_password": "newSecurePassword123!"
}
```

**Response:** `200 OK`

---

### 5.2 User Profile

#### `GET /api/v1/users/me`

Get current user profile.

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "id": "usr_abc123",
    "name": "João Silva",
    "email": "joao@email.com",
    "avatar_url": "https://storage.ironlog.app/avatars/usr_abc123.jpg",
    "weekly_goal": 4,
    "unit_system": "kg",
    "is_premium": true,
    "premium_expires_at": "2026-05-06T14:30:00Z",
    "stats": {
      "total_workouts": 48,
      "current_streak": 7,
      "longest_streak": 14,
      "level": 12,
      "xp": 4200,
      "level_title": "Guerreiro de Ferro"
    },
    "created_at": "2026-01-15T10:00:00Z"
  }
}
```

---

#### `PATCH /api/v1/users/me`

Update profile.

**Request:**
```json
{
  "name": "João Silva Santos",
  "weekly_goal": 5,
  "unit_system": "kg"
}
```

**Response:** `200 OK`

---

#### `POST /api/v1/users/me/avatar`

Upload avatar.

**Request:** `multipart/form-data` with `avatar` file

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "avatar_url": "https://storage.ironlog.app/avatars/usr_abc123.jpg?v=2"
  }
}
```

---

### 5.3 Sync

#### `POST /api/v1/sync/push`

Push local changes to cloud.

**Request:**
```json
{
  "operations": [
    {
      "type": "create",
      "entity": "workout_session",
      "id": "ws_local123",
      "data": {
        "name": "Peito & Tríceps",
        "started_at": "2026-04-06T08:00:00Z",
        "finished_at": "2026-04-06T08:42:00Z",
        "duration_minutes": 42,
        "total_volume_kg": 2840,
        "exercises": [
          {
            "exercise_id": "ex_supina",
            "weight_kg": 50,
            "reps": 12,
            "sets": 4
          }
        ]
      },
      "local_timestamp": "2026-04-06T08:42:00Z"
    },
    {
      "type": "update",
      "entity": "streak",
      "id": "streak_usr123",
      "data": {
        "current_streak": 7,
        "last_workout_date": "2026-04-06"
      },
      "local_timestamp": "2026-04-06T08:42:00Z"
    }
  ],
  "last_sync_at": "2026-04-05T20:00:00Z"
}
```

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "synced": [
      { "local_id": "ws_local123", "server_id": "ws_server456", "status": "ok" },
      { "local_id": "streak_usr123", "server_id": "streak_usr123", "status": "ok" }
    ],
    "conflicts": [],
    "server_timestamp": "2026-04-06T14:30:00Z"
  }
}
```

---

#### `GET /api/v1/sync/pull?last_sync_at=2026-04-05T20:00:00Z`

Pull server changes since last sync.

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "workout_sessions": [
      {
        "id": "ws_server789",
        "name": "Pernas",
        "started_at": "2026-04-05T09:00:00Z",
        "finished_at": "2026-04-05T09:55:00Z",
        "duration_minutes": 55,
        "total_volume_kg": 4120,
        "exercises": [...],
        "updated_at": "2026-04-05T09:55:00Z"
      }
    ],
    "achievements": [
      {
        "achievement_id": "perfect_week",
        "unlocked_at": "2026-04-06T08:42:00Z"
      }
    ],
    "has_more": false,
    "server_timestamp": "2026-04-06T14:30:00Z"
  }
}
```

---

#### `POST /api/v1/sync/resolve`

Resolve sync conflicts manually (future).

**Request:**
```json
{
  "entity": "workout_session",
  "id": "ws_123",
  "resolution": "local" | "server" | "custom",
  "custom_data": { }
}
```

**Response:** `200 OK`

---

### 5.4 Workouts (Cloud Mirror)

#### `GET /api/v1/workouts/templates`

List workout templates.

**Query Params:** `?cursor=xxx&limit=20`

**Response:** `200 OK`

---

#### `POST /api/v1/workouts/templates`

Create template.

**Request:**
```json
{
  "name": "Peito & Tríceps",
  "description": "Push day",
  "exercises": [
    {
      "exercise_id": "ex_supina",
      "order_index": 0,
      "default_weight": 50,
      "default_reps": 12,
      "default_sets": 4
    }
  ]
}
```

**Response:** `201 Created`

---

#### `GET /api/v1/workouts/templates/:id`

Get template details.

---

#### `PATCH /api/v1/workouts/templates/:id`

Update template.

---

#### `DELETE /api/v1/workouts/templates/:id`

Delete template.

**Response:** `204 No Content`

---

#### `GET /api/v1/workouts/sessions`

List workout sessions.

**Query Params:** `?cursor=xxx&limit=20&from=2026-03-01&to=2026-04-06`

---

#### `GET /api/v1/workouts/sessions/:id`

Get session details with exercises.

---

### 5.5 Exercises

#### `GET /api/v1/exercises`

List exercise library.

**Query Params:** `?muscle_group=chest&search=supina`

**Response:** `200 OK`
```json
{
  "success": true,
  "data": [
    {
      "id": "ex_supina",
      "name": "Supina Reta com Barra",
      "muscle_group": "chest",
      "is_default": true
    }
  ]
}
```

---

#### `POST /api/v1/exercises`

Create custom exercise.

**Request:**
```json
{
  "name": "Supina na Máquina X",
  "muscle_group": "chest"
}
```

**Response:** `201 Created`

---

### 5.6 Gamification

#### `GET /api/v1/gamification/streak`

Get current streak.

**Response:**
```json
{
  "success": true,
  "data": {
    "current_streak": 7,
    "longest_streak": 14,
    "last_workout_date": "2026-04-06",
    "weekly_goal": 4,
    "weekly_progress": 3
  }
}
```

---

#### `GET /api/v1/gamification/level`

Get user level.

---

#### `GET /api/v1/gamification/achievements`

List all achievements (unlocked + locked).

---

### 5.7 Health Check

#### `GET /api/v1/health`

**Response:** `200 OK`
```json
{
  "status": "ok",
  "timestamp": "2026-04-06T14:30:00Z",
  "version": "1.0.0",
  "database": "connected",
  "redis": "connected"
}
```

---

## 6. ENDPOINTS — PHASE 2 (Premium & Analytics)

### 6.1 Premium / Subscriptions

#### `GET /api/v1/premium/status`

Check premium subscription status.

---

#### `POST /api/v1/premium/webhook/revenuecat`

Webhook endpoint for RevenueCat events.

**Request:** (RevenueCat sends this)
```json
{
  "event": {
    "type": "INITIAL_PURCHASE",
    "user_id": "usr_abc123",
    "product_id": "ironlog_premium_monthly",
    "expires_at": "2026-05-06T14:30:00Z"
  }
}
```

**Response:** `200 OK`

---

#### `POST /api/v1/premium/export`

Request data export.

**Request:**
```json
{
  "format": "csv" | "pdf",
  "from": "2026-01-01",
  "to": "2026-04-06"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "export_id": "exp_123",
    "status": "processing",
    "estimated_completion": "2026-04-06T14:35:00Z"
  }
}
```

---

#### `GET /api/v1/premium/export/:id/status`

Check export status.

---

#### `GET /api/v1/premium/export/:id/download`

Download completed export.

---

### 6.2 Advanced Analytics

#### `GET /api/v1/analytics/summary`

Get workout summary.

**Query Params:** `?period=30d | 90d | 1y | all`

**Response:**
```json
{
  "success": true,
  "data": {
    "period": "30d",
    "total_workouts": 16,
    "total_volume_kg": 48500,
    "avg_duration_minutes": 45,
    "avg_weekly_frequency": 4,
    "most_trained_muscle_group": "chest",
    "personal_records": 3,
    "streak_info": {
      "current": 7,
      "longest_in_period": 12
    }
  }
}
```

---

#### `GET /api/v1/analytics/exercise/:exercise_id/progress`

Get exercise progress data.

**Response:**
```json
{
  "success": true,
  "data": {
    "exercise_id": "ex_supina",
    "exercise_name": "Supina Reta com Barra",
    "period": "90d",
    "data_points": [
      {
        "date": "2026-01-15",
        "weight_kg": 40,
        "reps": 12,
        "sets": 4,
        "volume_kg": 1920
      }
    ],
    "progression": {
      "start_weight": 40,
      "current_weight": 55,
      "max_weight": 58,
      "progress_percentage": 37.5
    },
    "estimated_1rm": {
      "current": 73.3,
      "max_in_period": 77.6
    }
  }
}
```

---

#### `GET /api/v1/analytics/heatmap`

Get workout frequency heatmap data.

**Response:**
```json
{
  "success": true,
  "data": {
    "year": 2026,
    "days": {
      "2026-01-15": 1,
      "2026-01-17": 1,
      "2026-01-18": 1
    }
  }
}
```

---

#### `GET /api/v1/analytics/weekly-volume`

Get weekly volume breakdown.

---

#### `GET /api/v1/analytics/muscle-group-distribution`

Get muscle group training distribution.

---

## 7. ENDPOINTS — PHASE 3 (Social & Community)

### 7.1 Social Feed

#### `GET /api/v1/social/feed`

Get community workout feed.

**Query Params:** `?cursor=xxx&limit=20&filter=trending | recent | following`

---

#### `POST /api/v1/social/workouts/:id/share`

Share a workout to feed.

---

#### `POST /api/v1/social/workouts/:id/like`

Like a shared workout.

---

#### `POST /api/v1/social/follow/:user_id`

Follow a user.

---

#### `GET /api/v1/social/users/:id`

Get public user profile.

---

### 7.2 Community Templates

#### `GET /api/v1/community/templates`

List popular community templates.

**Query Params:** `?cursor=xxx&limit=20&sort=popular | recent | trending`

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": "tpl_community_001",
      "name": "Push/Pull/Legs - Advanced",
      "author": {
        "id": "usr_pro123",
        "name": "Carlos PT",
        "avatar_url": "...",
        "is_professional": true
      },
      "description": "PPL split for intermediates",
      "workouts_count": 3,
      "total_exercises": 18,
      "uses_count": 1243,
      "rating": 4.8,
      "created_at": "2026-03-01T10:00:00Z"
    }
  ]
}
```

---

#### `POST /api/v1/community/templates/:id/clone`

Clone a community template to personal library.

---

#### `POST /api/v1/community/templates`

Publish template to community.

---

#### `GET /api/v1/community/templates/:id`

Get template details with reviews.

---

### 7.3 Challenges (Future)

#### `GET /api/v1/challenges`

List active challenges.

---

#### `POST /api/v1/challenges/:id/join`

Join a challenge.

---

#### `GET /api/v1/challenges/:id/leaderboard`

Get challenge leaderboard.

---

## 8. ENDPOINTS — PHASE 4 (Marketplace & Professionals)

### 8.1 Professional Marketplace

#### `GET /api/v1/professionals`

Search professionals.

**Query Params:**
```
?search=
&specialty=hipertrofia | emagrecimento | funcional
&min_rating=4.0
&max_price=200
&cursor=xxx
&limit=20
```

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": "pro_001",
      "user": {
        "id": "usr_pro123",
        "name": "Carlos Silva",
        "avatar_url": "...",
        "bio": "Educador físico há 10 anos, especialista em hipertrofia"
      },
      "credentials": {
        "cref": "CREF 012345-G/SP",
        "verified": true,
        "specialties": ["hipertrofia", "emagrecimento"],
        "experience_years": 10
      },
      "pricing": {
        "monthly_consultation": 149.90,
        "single_workout": 49.90,
        "package_3_months": 399.90
      },
      "stats": {
        "rating": 4.9,
        "total_reviews": 87,
        "active_students": 34
      },
      "availability": "available" | "waitlist" | "unavailable"
    }
  ]
}
```

---

#### `GET /api/v1/professionals/:id`

Get professional full profile.

---

#### `GET /api/v1/professionals/:id/reviews`

Get professional reviews.

---

#### `POST /api/v1/professionals/:id/contract`

Contract a professional.

**Request:**
```json
{
  "plan": "monthly_consultation",
  "payment_method_id": "pm_card_visa"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "contract_id": "con_001",
    "status": "active",
    "starts_at": "2026-04-06T14:30:00Z",
    "ends_at": "2026-05-06T14:30:00Z",
    "amount": 149.90
  }
}
```

---

### 8.2 Consultations

#### `GET /api/v1/consultations`

List user's active and past consultations.

---

#### `POST /api/v1/consultations`

Start a new consultation.

---

#### `GET /api/v1/consultations/:id`

Get consultation details.

---

#### `POST /api/v1/consultations/:id/messages`

Send message in consultation chat.

---

#### `GET /api/v1/consultations/:id/messages`

Get consultation chat history.

---

#### `POST /api/v1/consultations/:id/video-call`

Initiate video call (via WebRTC integration).

---

### 8.3 Professional-Managed Workouts

#### `POST /api/v1/professionals/:id/workouts`

Professional creates workout for student.

**Request (by professional):**
```json
{
  "student_id": "usr_student456",
  "name": "Treino A — Hipertrofia Peito",
  "exercises": [...],
  "notes": "Focar na excêntrica. 3s na descida."
}
```

---

#### `GET /api/v1/users/me/assigned-workouts`

Get workouts assigned by professional.

---

#### `PATCH /api/v1/users/me/assigned-workouts/:id/progress`

Report progress on assigned workout.

---

### 8.4 Professional Dashboard

#### `GET /api/v1/professional/dashboard`

Get professional dashboard stats.

**Response:**
```json
{
  "success": true,
  "data": {
    "active_students": 34,
    "new_students_this_month": 5,
    "revenue_this_month": 5097.60,
    "pending_messages": 12,
    "upcoming_consultations": 3,
    "avg_student_rating": 4.9
  }
}
```

---

#### `GET /api/v1/professional/students`

List professional's students.

---

#### `GET /api/v1/professional/students/:id/progress`

Get student progress report (for professional).

---

### 8.5 Payments

#### `POST /api/v1/payments/checkout-session`

Create Stripe/MercadoPago checkout session.

---

#### `POST /api/v1/payments/webhook`

Payment provider webhook.

---

#### `GET /api/v1/payments/invoices`

List user invoices.

---

## 9. ENDPOINTS — PHASE 1: AI INTEGRATED FROM DAY 1

> ⚡ Diferencial: IA integrada desde a Phase 1, não como feature futura.
> Todos os endpoints de IA abaixo estão disponíveis desde o lançamento.

### 9.1 AI — Progression Suggestions

#### `POST /api/v1/ai/suggest-progression`

Get AI-powered suggestion for next workout load.

**Model:** XGBoost regressor trained on anonymized user data + Epley 1RM formula.

**Request:**
```json
{
  "exercise_id": "ex_supina",
  "current_weight": 55.0,
  "current_reps": 12,
  "current_sets": 4,
  "history_sessions_count": 24,
  "days_since_last_session": 3
}
```

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "suggestion": {
      "recommended_weight": 57.5,
      "recommended_reps": 10,
      "recommended_sets": 4,
      "confidence": 0.85,
      "reasoning": "Você completou 3 sessões consecutivas com 55kg × 12 reps. "
                   "Baseado na sua progressão histórica (+37.5% em 3 meses), "
                   "você está pronto para aumentar carga.",
      "risk_level": "low",
      "estimated_success_probability": 0.92
    },
    "estimated_1rm": {
      "current": 73.3,
      "projected_next_month": 78.0,
      "method": "Epley + ML adjustment"
    },
    "similar_users_progression": {
      "count": 147,
      "avg_weekly_progress": 2.3,
      "avg_time_to_next_milestone": 14
    }
  }
}
```

---

### 9.2 AI — Plateau Detection

#### `POST /api/v1/ai/detect-plateau`

Check if user is in a training plateau with actionable suggestions.

**Model:** Time-series anomaly detection (Isolation Forest) + rule-based engine.

**Request:**
```json
{
  "user_id": "usr_abc123",
  "exercise_id": "ex_supina",
  "period_days": 30
}
```

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "is_plateau": true,
    "exercise_id": "ex_supina",
    "plateau_duration_days": 21,
    "severity": "moderate",
    "analysis": "Sua carga na Supina Reta estagnou em 58kg há 21 dias.",
    "contributing_factors": [
      "Volume semanal reduziu 15%",
      "Frequência de treino caiu de 4x para 3x",
      "Sem variação de exercício há 6 semanas"
    ],
    "suggestions": [
      {
        "type": "deload",
        "action": "Reduza a carga em 10% por 1 semana",
        "reasoning": "Deload permite recuperação do SNC",
        "expected_outcome": "Retomar progressão na semana seguinte"
      },
      {
        "type": "variation",
        "action": "Use halteres por 2 semanas",
        "reasoning": "Variação de estímulo quebra adaptação",
        "expected_outcome": "Novo estímulo neuromuscular"
      },
      {
        "type": "volume",
        "action": "Adicione 1 série por exercício",
        "reasoning": "Volume insuficiente para progresso",
        "expected_outcome": "Aumento de volume total semanal"
      }
    ]
  }
}
```

---

### 9.3 AI — Weekly Insights

#### `GET /api/v1/ai/weekly-insights`

Get AI-generated weekly insights about training patterns.

**Model:** LLM (GPT-4o-mini) fed with aggregated weekly stats + prompt template.

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "week": "2026-W15",
    "generated_at": "2026-04-06T09:00:00Z",
    "insights": [
      {
        "type": "positive",
        "category": "volume",
        "title": "Volume de Pernas subiu 15%",
        "description": "Seu volume total de Pernas subiu de 3.200kg para 3.680kg. "
                       "Continue assim! No ritmo atual, você atingirá 4.000kg "
                       "em ~3 semanas.",
        "data_points": {
          "previous_volume_kg": 3200,
          "current_volume_kg": 3680,
          "projected_next_milestone": 4000,
          "estimated_weeks_to_milestone": 3
        }
      },
      {
        "type": "warning",
        "category": "balance",
        "title": "Ombros negligenciados",
        "description": "Você não treina Ombros há 2 semanas. "
                       "Desequilíbrios musculares aumentam risco de lesão.",
        "data_points": {
          "last_trained": "2026-03-23",
          "days_since": 14,
          "recommended_action": "Adicione Ombros no próximo treino"
        }
      },
      {
        "type": "tip",
        "category": "consistency",
        "title": "Streak em risco",
        "description": "Seu streak de 7 dias será perdido se não treinar amanhã. "
                       "Que tal um treino leve de Core?",
        "data_points": {
          "current_streak": 7,
          "days_until_lost": 1
        }
      }
    ],
    "weekly_summary": {
      "total_workouts": 4,
      "total_volume_kg": 12450,
      "avg_duration_minutes": 42,
      "muscle_groups_hit": ["chest", "back", "legs", "core"],
      "muscle_groups_missed": ["shoulders"],
      "balance_score": 0.78
    }
  }
}
```

---

### 9.4 AI — Auto-Generate Workout Plan

#### `POST /api/v1/ai/generate-workout-plan`

Generate a complete workout plan based on user profile, goal, and available time.

**Model:** LLM + template matching + constraint solver.

**Request:**
```json
{
  "goal": "hipertrofia",
  "available_days_per_week": 4,
  "experience_level": "intermediário",
  "available_equipment": ["barra", "halteres", "máquinas", "cabo"],
  "injuries_or_limitations": ["dor lombar leve"],
  "preferred_split": "push_pull_legs",
  "session_duration_limit_minutes": 60
}
```

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "plan_name": "PPL 4 dias — Hipertrofia",
    "description": "Split Push/Pull/Legs adaptado para 4 dias, "
                   "alternando upper/lower com foco em hipertrofia.",
    "weekly_schedule": {
      "segunda": "push",
      "terca": "pull",
      "quarta": "descanso",
      "quinta": "legs",
      "sexta": "upper_weak_points",
      "sabado": "descanso",
      "domingo": "descanso"
    },
    "workouts": [
      {
        "name": "Push — Peito, Ombros, Tríceps",
        "estimated_duration": 55,
        "exercises": [
          {
            "exercise_id": "ex_supina",
            "name": "Supina Reta com Barra",
            "sets": 4,
            "reps": "8-12",
            "rest_seconds": 90,
            "notes": "Foco na excêntrica (3s descida)",
            "warmup_sets": [
              {"weight_pct": 0.5, "reps": 15},
              {"weight_pct": 0.7, "reps": 8}
            ]
          }
        ]
      }
    ],
    "progression_strategy": {
      "method": "double_progression",
      "description": "Aumente reps até o topo do range, depois aumente carga",
      "weekly_increase_pct": 2.5
    },
    "disclaimer": "Este plano foi gerado por IA e não substitui "
                  "orientação de um profissional de educação física."
  }
}
```

---

### 9.5 AI — Form Check (Photo Analysis)

#### `POST /api/v1/ai/analyze-form`

Upload a photo/video of exercise execution for AI form analysis.

**Model:** Computer Vision (pose estimation via MediaPipe) + rule-based form checker.

**Request:** `multipart/form-data` with `video` or `image` file + `exercise_id`

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "exercise_id": "ex_squat",
    "exercise_name": "Agachamento Livre",
    "overall_score": 7.5,
    "max_score": 10,
    "feedback": [
      {
        "aspect": "knee_alignment",
        "score": 8,
        "status": "good",
        "comment": "Joelhos alinhados com os pés. Bom!"
      },
      {
        "aspect": "depth",
        "score": 6,
        "status": "needs_improvement",
        "comment": "Profundidade abaixo do paralelo. "
                   "Tente descer um pouco mais."
      },
      {
        "aspect": "back_angle",
        "score": 8,
        "status": "good",
        "comment": "Tronco com inclinação adequada."
      },
      {
        "aspect": "bar_path",
        "score": 7,
        "status": "acceptable",
        "comment": "Barra com leve desvio frontal. "
                   "Mantenha próxima ao centro do pé."
      }
    ],
    "safety_flags": [],
    "overall_recommendation": "Boa execução geral. "
                              "Foque em aumentar a profundidade."
  }
}
```

---

### 9.6 AI — Smart Workout Logger

#### `POST /api/v1/ai/smart-log-exercise`

Log exercise using natural language input.

**Model:** LLM with structured output (JSON schema).

**Request:**
```json
{
  "natural_language": "fiz supina 60kg 3x10, depois crossover 3x12 no 40kg, "
                      "e tríceps corda leve 25kg 3x15. treino demorou uns 40 min"
}
```

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "parsed_exercises": [
      {
        "exercise_id": "ex_supina",
        "exercise_name": "Supina Reta com Barra",
        "weight_kg": 60.0,
        "reps": 10,
        "sets": 3
      },
      {
        "exercise_id": "ex_cable_crossover",
        "exercise_name": "Crossover",
        "weight_kg": 40.0,
        "reps": 12,
        "sets": 3
      },
      {
        "exercise_id": "ex_triceps_rope",
        "exercise_name": "Tríceps Corda",
        "weight_kg": 25.0,
        "reps": 15,
        "sets": 2
      }
    ],
    "inferred_duration_minutes": 40,
    "confidence": 0.94,
    "unrecognized_items": []
  }
}
```

---

### 9.7 AI — Training Partner Chat

#### `POST /api/v1/ai/chat`

Chat with AI training partner for motivation, tips, and accountability.

**Model:** LLM with system prompt as "motivational training partner" + workout context.

**Request:**
```json
{
  "message": "Tô desmotivado hoje, não tô com vontade de treinar",
  "context": {
    "current_streak": 7,
    "last_workout": "2026-04-05",
    "level": 12,
    "recent_achievement": "perfect_week"
  }
}
```

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "reply": "João, pensa comigo: você tá há 7 dias seguidos mandando ver! "
             "🔥 Quebrar essa sequência agora? Nah! 💪\n\n"
             "Sabe o que você pode fazer? Um treino mais leve, tipo 30 minutos. "
             "Às vezes o difícil é começar — depois flui!\n\n"
             "Lembra quando você começou com 40kg na supina? Agora tá em 55kg. "
             "Isso é +37.5%! Você tá evoluindo! 🚀",
    "suggested_action": {
      "type": "start_light_workout",
      "template_name": "Treino Leve — Core & Mobilidade",
      "estimated_duration_minutes": 30
    },
    "sentiment": "motivational",
    "response_time_ms": 1200
  }
}
```

---

## 10. AI ENGINE ARCHITECTURE

### 10.1 AI Feature Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    IRONLOG AI ENGINE                             │
│                                                                  │
│  ┌─ PROGRESSION ENGINE ──────────────────────────────────────┐  │
│  │ • XGBoost regressor para previsão de carga ideal          │  │
│  │ • Epley formula para 1RM estimado                         │  │
│  │ • Collaborative filtering (usuários similares)             │  │
│  │ • Atualização semanal com novos dados                     │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ PLATEAU DETECTION ──────────────────────────────────────┐  │
│  │ • Isolation Forest para anomalias em séries temporais     │  │
│  │ • Rule-based engine para fatores contribuintes            │  │
│  │ • Sugestões contextuais (deload, variação, volume)        │  │
│  │ • Alertas push automáticos                                │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ WEEKLY INSIGHTS ENGINE ─────────────────────────────────┐  │
│  │ • LLM (GPT-4o-mini) para análise de padrões              │  │
│  │ • Agregação semanal automática                            │  │
│  │ • Prompts customizados por perfil de usuário              │  │
│  │ • Cache de 24h para reduzir custos                        │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ WORKOUT PLAN GENERATOR ─────────────────────────────────┐  │
│  │ • LLM + constraint solver para treinos personalizados    │  │
│  │ • Template matching com biblioteca de exercícios          │  │
│  │ • Considera: objetivo, experiência, equipamentos, lesões  │  │
│  │ • Output estruturado (JSON) → templates no app            │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ SMART LOGGER ───────────────────────────────────────────┐  │
│  │ • LLM para parsear linguagem natural → dados estruturados │  │
│  │ • Reconhece: exercícios, cargas, reps, sets, tempo        │  │
│  │ • Fuzzy matching com biblioteca de exercícios             │  │
│  │ • Feedback de confiança do parse                          │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ FORM CHECK (Phase 5) ───────────────────────────────────┐  │
│  │ • MediaPipe para pose estimation                          │  │
│  │ • Rule-based form checker por exercício                   │  │
│  │ • Scores por aspecto (joelho, costas, barra, profundidade)│  │
│  │ • Flags de segurança                                      │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌─ AI CHAT PARTNER ────────────────────────────────────────┐  │
│  │ • LLM com system prompt de "personal trainer motivacional"│  │
│  │ • Contexto do usuário injetado (streak, nível, histórico) │  │
│  │ • Respostas em português brasileiro                       │  │
│  │ • Suggestions de ação acionáveis                          │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 10.2 AI Model Pipeline

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Raw Data    │───▶│  Features    │───▶│  Inference   │
│  (PostgreSQL)│    │  (Redis)     │    │  Engine      │
└──────────────┘    └──────────────┘    └──────┬───────┘
                                               │
                                    ┌──────────▼──────────┐
                                    │   Response Builder   │
                                    │   (Pydantic models)  │
                                    └──────────┬──────────┘
                                               │
                                    ┌──────────▼──────────┐
                                    │   FastAPI Endpoint   │
                                    │   → Client (App)     │
                                    └─────────────────────┘
```

### 10.3 Progression Model Details

```python
# ironlog/ai_engine/progression.py
from xgboost import XGBRegressor
import numpy as np

class ProgressionPredictor:
    """Predicts optimal next workout load."""

    FEATURES = [
        'current_weight', 'current_reps', 'current_sets',
        'session_count', 'days_since_last', 'weight_trend_7d',
        'weight_trend_30d', 'volume_trend_7d', 'volume_trend_30d',
        'streak_count', 'level', 'avg_rest_between_sessions',
        'exercise_frequency', 'muscle_group_volume_7d',
    ]

    def __init__(self):
        self.model = XGBRegressor(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
        )
        self.is_trained = False

    def extract_features(self, user_data: dict) -> np.ndarray:
        """Extract feature vector from user workout history."""
        return np.array([
            user_data['current_weight'],
            user_data['current_reps'],
            user_data['current_sets'],
            user_data['session_count'],
            user_data['days_since_last'],
            user_data.get('weight_trend_7d', 0),
            user_data.get('weight_trend_30d', 0),
            # ... more features
        ]).reshape(1, -1)

    def predict(self, user_data: dict) -> dict:
        """Predict next workout load with confidence."""
        if not self.is_trained:
            # Fallback to rule-based progression
            return self._rule_based_prediction(user_data)

        features = self.extract_features(user_data)
        weight_change = self.model.predict(features)[0]

        return {
            'recommended_weight': user_data['current_weight'] + weight_change,
            'recommended_reps': user_data['current_reps'],
            'recommended_sets': user_data['current_sets'],
            'confidence': self._calculate_confidence(user_data),
            'risk_level': self._assess_risk(weight_change, user_data),
        }

    def _rule_based_prediction(self, user_data: dict) -> dict:
        """Fallback: double progression method."""
        current = user_data['current_weight']
        reps = user_data['current_reps']
        sets = user_data['current_sets']

        # If user hit top of rep range, increase weight
        if reps >= 12:
            new_weight = round(current * 1.025 / 2.5) * 2.5  # Round to 2.5
            new_reps = 8
        else:
            new_weight = current
            new_reps = reps + (1 if reps < 12 else 0)

        return {
            'recommended_weight': new_weight,
            'recommended_reps': new_reps,
            'recommended_sets': sets,
            'confidence': 0.5,  # Lower confidence for rule-based
            'risk_level': 'low',
        }
```

### 10.4 LLM Integration (Insights + Chat)

```python
# ironlog/ai_engine/llm_service.py
from openai import AsyncOpenAI
from pydantic import BaseModel

class WeeklyInsightGenerator:
    """Generates weekly insights using LLM."""

    SYSTEM_PROMPT = """Você é um assistente de análise de treinos.
Analise os dados semanais do usuário e gere insights acionáveis.
Use tom motivacional mas honesto. Dados sempre em português brasileiro."""

    def __init__(self, api_key: str):
        self.client = AsyncOpenAI(api_key=api_key)

    async def generate_insights(self, weekly_data: dict) -> dict:
        """Generate weekly insight report."""
        prompt = self._build_prompt(weekly_data)

        response = await self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=500,
        )

        return self._parse_response(response.choices[0].message.content)

    def _build_prompt(self, data: dict) -> str:
        return f"""Analise a semana do usuário:
- Treinos: {data['total_workouts']}
- Volume total: {data['total_volume_kg']}kg
- Duração média: {data['avg_duration_minutes']}min
- Grupos treinados: {data['muscle_groups_hit']}
- Grupos não treinados: {data['muscle_groups_missed']}
- Streak atual: {data['current_streak']} dias
- Recorde pessoal: {data.get('personal_records', [])}

Gere 3 insights:
1. Algo positivo (se houver progresso)
2. Um alerta (se houver desequilíbrio)
3. Uma dica prática

Use dados concretos. Seja específico. Motive."""


class AIChatPartner:
    """AI training partner chat."""

    SYSTEM_PROMPT = """Você é o parceiro de treino do IronLog.
É motivacional, encorajador, mas honesto.
Use dados do histórico do usuário para dar conselhos específicos.
NUNCA dê conselhos médicos ou de saúde.
SEMPRE inclua disclaimer quando apropriado.
Responda em português brasileiro."""

    def __init__(self, api_key: str):
        self.client = AsyncOpenAI(api_key=api_key)

    async def chat(
        self,
        message: str,
        user_context: dict,
        chat_history: list[dict] = None,
    ) -> str:
        """Chat with AI training partner."""
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
        ]

        # Inject user context
        context = (
            f"Contexto do usuário:\n"
            f"- Nome: {user_context['name']}\n"
            f"- Streak: {user_context['current_streak']} dias\n"
            f"- Nível: {user_context['level']} ({user_context['level_title']})\n"
            f"- Total treinos: {user_context['total_workouts']}\n"
            f"- Último treino: {user_context['last_workout']}\n"
            f"- Conquista recente: {user_context.get('recent_achievement', 'Nenhuma')}"
        )
        messages.append({"role": "system", "content": context})

        # Add chat history
        if chat_history:
            messages.extend(chat_history[-10:])  # Last 10 messages

        messages.append({"role": "user", "content": message})

        response = await self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.9,  # More creative for chat
            max_tokens=300,
        )

        return response.choices[0].message.content
```

### 10.5 Feature Engineering (PostgreSQL + Redis)

```sql
-- pgvector extension for similarity search
CREATE EXTENSION IF NOT EXISTS vector;

-- Exercise embeddings (for similar user matching)
CREATE TABLE exercise_embeddings (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exercise_id     UUID NOT NULL REFERENCES exercises(id),
    user_id         UUID NOT NULL REFERENCES users(id),
    embedding       vector(1536),  -- OpenAI text-embedding-3-small
    metadata        JSONB,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Feature cache (Redis)
-- Key: feature:{user_id}:{exercise_id}:progression
-- Value: { "weight_trend_7d": 2.5, "volume_trend_30d": 5.2, ... }
-- TTL: 1 hour

-- Key: feature:{user_id}:weekly_summary
-- Value: { "total_workouts": 4, "total_volume_kg": 12450, ... }
-- TTL: 24 hours
```

### 10.6 AI Cost Management

| Feature | Model | Cost per Call | Daily Budget | Max Calls/Day |
|---------|-------|--------------|--------------|---------------|
| Progression | XGBoost (local) | $0.00 | Free | Unlimited |
| Plateau Detection | Isolation Forest (local) | $0.00 | Free | Unlimited |
| Weekly Insights | GPT-4o-mini | ~$0.002 | $5.00 | 2,500 |
| Workout Plan Gen | GPT-4o-mini | ~$0.01 | $3.00 | 300 |
| Smart Logger | GPT-4o-mini | ~$0.003 | $5.00 | 1,600 |
| AI Chat | GPT-4o-mini | ~$0.005 | $10.00 | 2,000 |
| Form Check | MediaPipe (local) | $0.00 | Free | Unlimited |

**Total estimated AI cost:** ~$23/day (~$700/month) at 10k active users

### 10.7 AI Privacy & Ethics

```
┌─────────────────────────────────────────────────────┐
│  AI ETHICS POLICY                                    │
│                                                      │
│  1. DISCLAIMER: Todo output de IA inclui:            │
│     "Não substitui orientação profissional"          │
│                                                      │
│  2. DATA: Dados anonimizados para treino de modelos  │
│     - Sem PII nos datasets de ML                     │
│     - Opt-in para uso de dados                       │
│                                                      │
│  3. SAFETY: Modelos bloqueiam:                       │
│     - Conselhos médicos                              │
│     - Doses/suplementação                            │
│     - Diagnósticos                                   │
│     - Exercícios com risco de lesão                   │
│                                                      │
│  4. TRANSPARENCY:                                    │
│     - Usuário sabe que está falando com IA           │
│     - Confidence score em todas as sugestões         │
│     - Opção de desligar todas features de IA         │
│                                                      │
│  5. HUMAN OVERRIDE:                                  │
│     - Sempre sugere consultar profissional           │
│     - Flags de segurança encaminhados a humano       │
│     - Chat escalável para profissional real           │
└─────────────────────────────────────────────────────┘
```

---

## 11. DATABASE SCHEMA (SERVER)

### 11.1 Engine: PostgreSQL 16

### 11.2 Core Tables

```sql
-- USERS
CREATE TABLE users (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email               TEXT UNIQUE NOT NULL,
    password_hash       TEXT NOT NULL,
    name                TEXT NOT NULL,
    avatar_url          TEXT,
    weekly_goal         INTEGER DEFAULT 4,
    unit_system         TEXT DEFAULT 'kg',
    email_verified_at   TIMESTAMPTZ,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- USER DEVICES (for multi-device sync)
CREATE TABLE user_devices (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_id           TEXT NOT NULL,
    platform            TEXT NOT NULL, -- 'ios', 'android'
    app_version         TEXT,
    last_active_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, device_id)
);

-- REFRESH TOKENS
CREATE TABLE refresh_tokens (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token               TEXT UNIQUE NOT NULL,
    device_id           TEXT,
    expires_at          TIMESTAMPTZ NOT NULL,
    revoked_at          TIMESTAMPTZ,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- PASSWORD RESET TOKENS
CREATE TABLE password_reset_tokens (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token               TEXT UNIQUE NOT NULL,
    expires_at          TIMESTAMPTZ NOT NULL,
    used_at             TIMESTAMPTZ,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- EXERCISES (Global library)
CREATE TABLE exercises (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                TEXT NOT NULL,
    muscle_group        TEXT NOT NULL,
    is_default          BOOLEAN DEFAULT TRUE,
    created_by          UUID REFERENCES users(id),
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- WORKOUT TEMPLATES
CREATE TABLE workout_templates (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name                TEXT NOT NULL,
    description         TEXT,
    is_published        BOOLEAN DEFAULT FALSE,
    clone_count         INTEGER DEFAULT 0,
    order_index         INTEGER DEFAULT 0,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- WORKOUT TEMPLATE EXERCISES
CREATE TABLE workout_template_exercises (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id         UUID NOT NULL REFERENCES workout_templates(id) ON DELETE CASCADE,
    exercise_id         UUID NOT NULL REFERENCES exercises(id),
    order_index         INTEGER DEFAULT 0,
    default_weight      REAL,
    default_reps        INTEGER,
    default_sets        INTEGER
);

-- WORKOUT SESSIONS
CREATE TABLE workout_sessions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    template_id         UUID REFERENCES workout_templates(id),
    name                TEXT NOT NULL,
    started_at          TIMESTAMPTZ NOT NULL,
    finished_at         TIMESTAMPTZ,
    duration_minutes    INTEGER,
    total_volume_kg     REAL DEFAULT 0,
    notes               TEXT,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- WORKOUT SESSION EXERCISES
CREATE TABLE workout_session_exercises (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id          UUID NOT NULL REFERENCES workout_sessions(id) ON DELETE CASCADE,
    exercise_id         UUID NOT NULL REFERENCES exercises(id),
    weight_kg           REAL,
    reps                INTEGER,
    sets                INTEGER,
    order_index         INTEGER,
    notes               TEXT
);

-- ACHIEVEMENTS (Global definitions)
CREATE TABLE achievements (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code                TEXT UNIQUE NOT NULL,
    name                TEXT NOT NULL,
    description         TEXT NOT NULL,
    icon_code           TEXT,
    category            TEXT
);

-- USER ACHIEVEMENTS
CREATE TABLE user_achievements (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    achievement_id      UUID NOT NULL REFERENCES achievements(id),
    unlocked_at         TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, achievement_id)
);

-- USER STREAKS
CREATE TABLE user_streaks (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID UNIQUE NOT NULL REFERENCES users(id),
    current_streak      INTEGER DEFAULT 0,
    longest_streak      INTEGER DEFAULT 0,
    last_workout_date   DATE,
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- USER LEVELS
CREATE TABLE user_levels (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID UNIQUE NOT NULL REFERENCES users(id),
    level               INTEGER DEFAULT 1,
    xp                  INTEGER DEFAULT 0,
    title               TEXT,
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- SUBSCRIPTIONS
CREATE TABLE subscriptions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    provider            TEXT NOT NULL, -- 'revenuecat', 'stripe', 'mercadopago'
    provider_id         TEXT NOT NULL,
    status              TEXT NOT NULL, -- 'active', 'expired', 'cancelled', 'trial'
    plan                TEXT NOT NULL, -- 'monthly', 'annual'
    starts_at           TIMESTAMPTZ NOT NULL,
    expires_at          TIMESTAMPTZ,
    cancelled_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- EXPORTS
CREATE TABLE exports (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    format              TEXT NOT NULL, -- 'csv', 'pdf'
    status              TEXT NOT NULL, -- 'processing', 'completed', 'failed'
    file_url            TEXT,
    expires_at          TIMESTAMPTZ,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- SOCIAL: SHARED WORKOUTS
CREATE TABLE shared_workouts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    session_id          UUID NOT NULL REFERENCES workout_sessions(id),
    caption             TEXT,
    likes_count         INTEGER DEFAULT 0,
    comments_count      INTEGER DEFAULT 0,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- SOCIAL: LIKES
CREATE TABLE workout_likes (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workout_id          UUID NOT NULL REFERENCES shared_workouts(id) ON DELETE CASCADE,
    user_id             UUID NOT NULL REFERENCES users(id),
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(workout_id, user_id)
);

-- SOCIAL: FOLLOWS
CREATE TABLE follows (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    follower_id         UUID NOT NULL REFERENCES users(id),
    following_id        UUID NOT NULL REFERENCES users(id),
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(follower_id, following_id),
    CHECK (follower_id != following_id)
);

-- PROFESSIONALS
CREATE TABLE professionals (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID UNIQUE NOT NULL REFERENCES users(id),
    cref                TEXT UNIQUE,
    cref_verified       BOOLEAN DEFAULT FALSE,
    bio                 TEXT,
    specialties         TEXT[],
    experience_years    INTEGER,
    avg_rating          REAL DEFAULT 0,
    total_reviews       INTEGER DEFAULT 0,
    active_students     INTEGER DEFAULT 0,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- PROFESSIONAL PRICING
CREATE TABLE professional_pricing (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    professional_id     UUID NOT NULL REFERENCES professionals(id) ON DELETE CASCADE,
    plan                TEXT NOT NULL, -- 'monthly_consultation', 'single_workout', 'package_3_months'
    price               REAL NOT NULL,
    currency            TEXT DEFAULT 'BRL',
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- PROFESSIONAL REVIEWS
CREATE TABLE professional_reviews (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    professional_id     UUID NOT NULL REFERENCES professionals(id),
    reviewer_id         UUID NOT NULL REFERENCES users(id),
    rating              INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment             TEXT,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(professional_id, reviewer_id)
);

-- CONTRACTS (Student-Professional)
CREATE TABLE contracts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    professional_id     UUID NOT NULL REFERENCES professionals(id),
    student_id          UUID NOT NULL REFERENCES users(id),
    plan                TEXT NOT NULL,
    status              TEXT NOT NULL DEFAULT 'active',
    starts_at           TIMESTAMPTZ NOT NULL,
    ends_at             TIMESTAMPTZ,
    amount              REAL NOT NULL,
    currency            TEXT DEFAULT 'BRL',
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- CONSULTATION MESSAGES
CREATE TABLE consultation_messages (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    contract_id         UUID NOT NULL REFERENCES contracts(id) ON DELETE CASCADE,
    sender_id           UUID NOT NULL REFERENCES users(id),
    message             TEXT NOT NULL,
    is_read             BOOLEAN DEFAULT FALSE,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- AI SUGGESTIONS LOG
CREATE TABLE ai_suggestions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    exercise_id         UUID REFERENCES exercises(id),
    suggestion_type     TEXT NOT NULL, -- 'progression', 'plateau_detection', 'weekly_insights'
    suggestion_data     JSONB,
    was_accepted        BOOLEAN,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- AUDIT LOG
CREATE TABLE audit_logs (
    id                  BIGSERIAL PRIMARY KEY,
    user_id             UUID REFERENCES users(id),
    action              TEXT NOT NULL,
    entity_type         TEXT,
    entity_id           UUID,
    metadata            JSONB,
    ip_address          INET,
    user_agent          TEXT,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);
```

### 11.3 Indexes

```sql
-- Auth
CREATE INDEX idx_refresh_tokens_user ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_token ON refresh_tokens(token);

-- Workouts
CREATE INDEX idx_workout_sessions_user_date ON workout_sessions(user_id, started_at DESC);
CREATE INDEX idx_workout_sessions_user_template ON workout_sessions(user_id, template_id);
CREATE INDEX idx_session_exercises_session ON workout_session_exercises(session_id);
CREATE INDEX idx_template_exercises_template ON workout_template_exercises(template_id);

-- Social
CREATE INDEX idx_shared_workouts_created ON shared_workouts(created_at DESC);
CREATE INDEX idx_shared_workouts_user ON shared_workouts(user_id);
CREATE INDEX idx_workout_likes_workout ON workout_likes(workout_id);
CREATE INDEX idx_follows_follower ON follows(follower_id);
CREATE INDEX idx_follows_following ON follows(following_id);

-- Marketplace
CREATE INDEX idx_professionals_specialties ON professionals USING GIN(specialties);
CREATE INDEX idx_professionals_rating ON professionals(avg_rating DESC);
CREATE INDEX idx_contracts_student ON contracts(student_id);
CREATE INDEX idx_contracts_professional ON contracts(professional_id);

-- Audit
CREATE INDEX idx_audit_logs_user ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_created ON audit_logs(created_at DESC);
```

---

## 12. AUTHENTICATION & AUTHORIZATION

### 12.1 JWT Token Structure

```json
{
  "sub": "usr_abc123",
  "email": "joao@email.com",
  "is_premium": true,
  "device_id": "device-uuid",
  "iat": 1712412600,
  "exp": 1712416200,
  "iss": "api.ironlog.app"
}
```

### 12.2 Token Lifecycle

```
1. Login/Register → Access Token (1h) + Refresh Token (30d)
2. Access Token used for all API requests
3. On expiry (401) → Call /auth/refresh with Refresh Token
4. Refresh Token rotation → New Access + New Refresh Token
5. Old Refresh Token invalidated (one-time use)
6. Logout → Revoke all Refresh Tokens for device
```

### 12.3 Authorization Middleware

```python
# FastAPI route protection examples
from fastapi import Depends, HTTPException
from ironlog.auth import get_current_user, require_premium

@app.get("/premium/stats")
async def get_premium_stats(user=Depends(require_premium)):
    ...

@app.post("/workouts")
async def create_workout(data: WorkoutCreate, user=Depends(get_current_user)):
    ...

@app.get("/exercises")
async def list_exercises():  # public
    ...

@app.get("/health")
async def health_check():  # public
    ...
```

### 12.4 Role-Based Access

```python
from enum import Enum
from functools import wraps

class UserRole(str, Enum):
    USER = "user"
    PROFESSIONAL = "professional"
    ADMIN = "admin"

# Permissions matrix
PERMISSIONS = {
    UserRole.USER: {
        "workout": ["create", "read", "update", "delete"],
        "social": ["create", "read", "update", "delete"],
        "professional": ["search", "contract", "review"],
    },
    UserRole.PROFESSIONAL: {
        "workout": ["create", "read", "update", "delete", "assign"],
        "student": ["read_progress", "create_workout", "message"],
    },
    UserRole.ADMIN: {
        "*": ["*"],
    }
}

def require_permission(resource: str, action: str):
    """Decorator for permission-based access."""
    def decorator(func):
        @wraps(func)
        async def wrapper(user=Depends(get_current_user), *args, **kwargs):
            user_perms = PERMISSIONS.get(user.role, {})
            if action not in user_perms.get(resource, []):
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            return await func(user=user, *args, **kwargs)
        return wrapper
    return decorator
```

---

## 13. RATE LIMITING & THROTTLING

### 13.1 Rate Limit Tiers

```python
# ironlog/middleware/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

RATE_LIMITS = {
    # Public endpoints
    "public": {"limit": "100/15minutes"},

    # Auth endpoints (stricter)
    "auth": {"limit": "20/15minutes"},

    # Authenticated users
    "authenticated": {"limit": "60/minute"},

    # Sync endpoints (higher limits)
    "sync": {"limit": "30/minute"},

    # AI endpoints (expensive)
    "ai": {"limit": "10/hour"},

    # Premium users (higher limits)
    "premium": {"limit": "120/minute"},
}

# Usage
@app.post("/auth/login")
@limiter.limit("20/15minutes")
async def login(request: Request, data: LoginInput):
    ...

@app.post("/ai/suggest-progression")
@limiter.limit("10/hour")
async def suggest_progression(request: Request, user=Depends(get_current_user)):
    ...
```

### 13.2 Rate Limit Headers

```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1712416260
```

### 13.3 DDoS Protection

- Cloudflare WAF (Layer 7)
- IP-based rate limiting
- Request size limits (1MB max body)
- Slowloris protection (request timeout)

---

## 14. CACHING STRATEGY

### 14.1 Cache Layers

```
┌─────────────────────────────────────────────┐
│  CDN (Cloudflare)                            │
│  Static assets, API responses (public)       │
│  TTL: 5min - 1hr                            │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│  Redis (Application Cache)                  │
│  ├─ Session data                            │
│  ├─ Rate limiting counters                  │
│  ├─ Hot data (leaderboards, trending)       │
│  ├─ Feature flags                           │
│  └─ API response cache (user-specific)      │
│  TTL: 1min - 24hr                           │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│  PostgreSQL (Source of Truth)               │
│  All persistent data                        │
└─────────────────────────────────────────────┘
```

### 14.2 Redis Key Patterns

```
# User data
user:{user_id}:profile          → JSON (TTL: 1h)
user:{user_id}:streak           → JSON (TTL: 24h)
user:{user_id}:level            → JSON (TTL: 1h)

# Rate limiting
rl:{ip}:auth                    → counter (TTL: 15min)
rl:{user_id}:api               → counter (TTL: 1min)

# Social cache
social:feed:trending            → JSON array (TTL: 5min)
social:feed:recent              → JSON array (TTL: 1min)

# Marketplace
professional:{id}:profile       → JSON (TTL: 1h)
professionals:search:{hash}     → JSON array (TTL: 10min)
```

### 14.3 Cache Invalidation

```python
# ironlog/services/cache.py
import aioredis
import json
from sqlalchemy.ext.asyncio import AsyncSession

class CacheService:
    """Cache-aside pattern with Redis."""

    def __init__(self, redis: aioredis.Redis, db: AsyncSession):
        self.redis = redis
        self.db = db

    async def get_user_profile(self, user_id: str) -> dict | None:
        key = f"user:{user_id}:profile"
        cached = await self.redis.get(key)
        if cached:
            return json.loads(cached)

        # Cache miss — fetch from DB
        user = await self.db.get(User, user_id)
        if user:
            await self.redis.setex(key, 3600, json.dumps(user.to_dict()))
        return user.to_dict() if user else None

    async def invalidate_user_profile(self, user_id: str):
        key = f"user:{user_id}:profile"
        await self.redis.delete(key)

    async def update_user_profile(self, user_id: str, data: dict):
        # Write-through: update DB and cache
        user = await self.db.get(User, user_id)
        for key, value in data.items():
            setattr(user, key, value)
        await self.db.commit()

        # Update cache
        await self.redis.setex(
            f"user:{user_id}:profile",
            3600,
            json.dumps(user.to_dict()),
        )
```

---

## 15. FILE STORAGE

### 15.1 Provider: AWS S3 or Cloudflare R2

| Aspect | AWS S3 | Cloudflare R2 |
|--------|--------|---------------|
| Cost | $0.023/GB | $0.015/GB |
| Egress | $0.09/GB | **FREE** |
| CDN | CloudFront (extra) | Built-in |
| Recommendation | Good | ✅ Better (no egress fees) |

### 15.2 Storage Structure

```
ironlog-files/
├── avatars/
│   └── {user_id}/
│       └── avatar_{timestamp}.jpg
├── exports/
│   └── {user_id}/
│       └── export_{export_id}_{timestamp}.csv
└── professional/
    └── {professional_id}/
        ├── avatar_{timestamp}.jpg
        └── credentials_{timestamp}.pdf
```

### 15.3 Upload Flow

```
1. App requests upload URL: POST /api/v1/users/me/avatar
2. Server generates presigned URL (S3/R2)
3. App uploads directly to storage (bypasses server)
4. Server updates user profile with new avatar URL
5. CDN serves cached version
```

### 15.4 File Size Limits

| File Type | Max Size |
|-----------|----------|
| Avatar | 5 MB |
| Export (CSV) | 50 MB |
| Export (PDF) | 100 MB |
| Professional credentials | 10 MB |

---

## 16. REAL-TIME COMMUNICATION

### 16.1 WebSocket Usage (FastAPI native)

```python
# ironlog/websockets/manager.py
from fastapi import WebSocket
from typing import Dict, Set

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.user_rooms: Dict[str, Set[str]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.active_connections[user_id] = websocket

    async def disconnect(self, user_id: str):
        self.active_connections.pop(user_id, None)

    async def send_to_user(self, user_id: str, data: dict):
        if user_id in self.active_connections:
            ws = self.active_connections[user_id]
            await ws.send_json(data)

    async def send_to_room(self, room: str, data: dict):
        """Send to all users in a room."""
        for user_id in self.user_rooms.get(room, set()):
            await self.send_to_user(user_id, data)


# Events:
# ├─ consultation:new_message     — Chat in professional consultations
# ├─ workout:assigned             — Professional assigns workout to student
# ├─ achievement:unlocked         — Real-time achievement notification
# ├─ sync:completed               — Sync completion notification
# └─ presence:user_online         — User presence (future)
```

### 16.2 WebSocket Rooms

```python
# Room structure
# user:{user_id}           — Personal notifications
# consultation:{contract_id} — Consultation chat
# professional:{pro_id}    — Professional broadcast
```

### 16.3 Fallback & FastAPI WebSocket

```python
# ironlog/routers/websocket.py
from fastapi import APIRouter, WebSocket, Depends

router = APIRouter()

@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    manager = get_manager()
    await manager.connect(websocket, user_id)

    try:
        while True:
            data = await websocket.receive_json()
            # Handle incoming messages
            await handle_message(data, user_id)
    except WebSocketDisconnect:
        await manager.disconnect(user_id)

# Fallback: WebSocket unavailable → HTTP long polling
# Push notifications for critical events when app is backgrounded
```

---

## 17. BACKGROUND JOBS

### 17.1 Queue System: Celery + Redis

```python
# ironlog/celery_app.py
from celery import Celery

celery_app = Celery(
    "ironlog",
    broker="redis://localhost:6379/1",
    backend="redis://localhost:6379/2",
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Sao_Paulo",
    enable_utc=True,

    # Queue configs
    task_queues={
        "email": {"exchange": "email", "routing_key": "email"},
        "exports": {"exchange": "exports", "routing_key": "exports"},
        "sync": {"exchange": "sync", "routing_key": "sync"},
        "ai": {"exchange": "ai", "routing_key": "ai"},
        "achievements": {"exchange": "achievements", "routing_key": "achievements"},
    },

    # Concurrency
    task_concurrency_limits={
        "ironlog.tasks.email.send_welcome_email": 5,
        "ironlog.tasks.exports.generate_csv": 2,
        "ironlog.tasks.ai.generate_insights": 3,
    },

    # Retry
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_annotations={
        "*": {
            "retry_backoff": True,
            "max_retries": 3,
        },
    },

    # Beat schedule (cron jobs)
    beat_schedule={
        "update-streaks": {
            "task": "ironlog.tasks.streaks.update_all_streaks",
            "schedule": crontab(hour=0, minute=0),  # Daily at midnight
        },
        "weekly-insights": {
            "task": "ironlog.tasks.ai.generate_weekly_insights",
            "schedule": crontab(hour=9, day_of_week=1),  # Monday 9am
        },
        "cleanup-tokens": {
            "task": "ironlog.tasks.cleanup.expire_old_tokens",
            "schedule": crontab(hour=3, minute=0),  # Daily 3am
        },
        "cleanup-exports": {
            "task": "ironlog.tasks.cleanup.delete_expired_exports",
            "schedule": crontab(hour=4, minute=0),  # Daily 4am
        },
    },
)
```

### 17.2 Task Definitions

```python
# ironlog/tasks/email.py
from ironlog.celery_app import celery_app

@celery_app.task(bind=True, max_retries=3, queue="email")
def send_welcome_email(self, user_id: str):
    try:
        email_service.send(user_id, template="welcome")
    except Exception as e:
        self.retry(exc=e, countdown=60 * (2 ** self.request.retries))

@celery_app.task(queue="email")
def send_streak_warning(user_id: str):
    ...

@celery_app.task(queue="email")
def send_weekly_summary(user_id: str, week_data: dict):
    ...


# ironlog/tasks/ai.py
@celery_app.task(bind=True, max_retries=2, queue="ai")
def generate_weekly_insights_for_all_users():
    """Celery beat scheduled task."""
    users = get_active_users()
    for user in users:
        weekly_data = aggregate_weekly_stats(user.id)
        insights = ai_engine.generate_insights(weekly_data)
        cache.set(f"insights:{user.id}:{weekly_data['week']}", insights)

@celery_app.task(bind=True, max_retries=2, queue="ai")
def detect_plateaus_for_user(self, user_id: str):
    """Check all exercises for plateau patterns."""
    exercises = get_user_exercises(user_id)
    for exercise in exercises:
        analysis = ai_engine.detect_plateau(user_id, exercise.id)
        if analysis["is_plateau"]:
            notification_service.send(user_id, analysis)


# ironlog/tasks/streaks.py
@celery_app.task(queue="achievements")
def update_all_streaks():
    """Daily cron: check and update all user streaks."""
    users = get_all_active_users()
    for user in users:
        update_streak(user.id)
        check_achievements(user.id)


# ironlog/tasks/exports.py
@celery_app.task(bind=True, max_retries=1, queue="exports")
def generate_csv_export(self, export_id: str, user_id: str, date_range: dict):
    """Generate CSV export file."""
    data = export_service.fetch_data(user_id, date_range)
    file_url = export_service.write_csv(data)
    export_service.mark_completed(export_id, file_url)
    notification_service.send(user_id, "Export ready for download")
```

### 17.3 Job Types Summary

```
Email jobs:
├─ send_welcome_email
├─ send_password_reset
├─ send_weekly_summary
├─ send_streak_warning
└─ send_premium_trial_expiring

Data processing jobs:
├─ process_sync_batch
├─ generate_csv_export
├─ generate_pdf_export
├─ update_all_streaks
└─ check_achievements

AI jobs:
├─ generate_weekly_insights
├─ detect_plateaus_for_user
├─ train_progression_model        (weekly, heavy)
└─ retrain_embeddings             (monthly)

Cleanup jobs:
├─ expire_old_tokens       (daily, 3am)
├─ delete_expired_exports  (daily, 4am)
├─ archive_audit_logs      (weekly)
└─ cleanup_stale_sync_logs (weekly)
```

---

## 18. MONITORING & OBSERVABILITY

### 18.1 Metrics

```
Application:
├─ Request rate (req/s)
├─ Response time (p50, p95, p99)
├─ Error rate (% 5xx)
├─ Active WebSocket connections
└─ Celery queue depth (tasks pending)

Database:
├─ Connection pool usage
├─ Query duration (slow queries > 100ms)
├─ Deadlocks
└─ Storage growth

Cache:
├─ Hit rate
├─ Memory usage
└─ Eviction rate

AI:
├─ Inference latency (p50, p95)
├─ LLM API call cost ($/day)
├─ Model prediction accuracy
└─ Plateau detection precision

Infrastructure:
├─ CPU usage
├─ Memory usage
├─ Network I/O
└─ Disk I/O
```

### 18.2 Tools

| Tool | Purpose |
|------|---------|
| **Prometheus** | Metrics collection |
| **Grafana** | Dashboards & alerting |
| **Sentry** | Error tracking (Python SDK) |
| **OpenTelemetry** | Distributed tracing |
| **Structlog** | Structured logging |

### 18.3 Alerts

| Condition | Severity | Action |
|-----------|----------|--------|
| Error rate > 1% | Critical | Page on-call |
| p99 latency > 2s | Warning | Investigate |
| Database CPU > 80% | Warning | Scale up |
| Celery queue > 1000 | Warning | Scale workers |
| Disk usage > 85% | Warning | Clean up / expand |
| AI cost > $50/day | Warning | Review LLM usage |
| Service down | Critical | Page on-call |

### 18.4 Logging

```python
# ironlog/logging_config.py
import structlog

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(0),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Usage
logger.info(
    "workout_completed",
    user_id="usr_abc123",
    duration_minutes=42,
    total_volume_kg=2840,
    exercise_count=6,
)

# Structured log format
# {
#   "level": "info",
#   "timestamp": "2026-04-06T14:30:00Z",
#   "service": "ironlog-api",
#   "event": "workout_completed",
#   "user_id": "usr_abc123",
#   "duration_minutes": 42,
#   "total_volume_kg": 2840
# }
```

---

## 19. SECURITY

### 19.1 Security Measures

| Measure | Implementation |
|---------|---------------|
| **HTTPS** | Enforced (TLS 1.3) |
| **HSTS** | max-age=31536000 |
| **CORS** | Whitelist app domains |
| **Security Headers** | fastapi-limiter + custom middleware |
| **SQL Injection** | SQLAlchemy (parameterized queries) |
| **XSS** | CSP headers, input sanitization |
| **CSRF** | Not applicable (API, no cookies) |
| **Password Hashing** | bcrypt (via passlib, cost factor 12) |
| **Input Validation** | Pydantic v2 |
| **Audit Logging** | All mutations logged |

### 19.2 Password Hashing

```python
# ironlog/auth/hashing.py
from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,
)

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)
```

### 19.3 Data Protection

```
At Rest:
├─ Database encryption (PG encrypted volumes)
├─ S3/R2 server-side encryption (SSE-S3)
└─ Redis encryption (in-transit only)

In Transit:
├─ TLS 1.3 for all connections
└─ Certificate pinning (app-side, future)
```

### 19.4 Security Headers

```python
# ironlog/middleware/security.py
from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["api.ironlog.app", "*.ironlog.app"],
)

@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Content-Security-Policy"] = "default-src 'none'"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response
```

### 19.5 Vulnerability Scanning

- **Dependabot**: Auto-update dependencies
- **Safety**: Python vulnerability scanning (`safety check`)
- **Trivy**: Container image scanning
- **OWASP ZAP**: API security testing (monthly)

---

## 20. DEPLOYMENT & INFRASTRUCTURE

### 20.1 Infrastructure (Phase 1-3)

```
Provider: DigitalOcean / Render / AWS

Phase 1-3 (0-10k users):
├─ 1x API Server (FastAPI, 4GB RAM, 2 vCPU)
├─ 1x Managed PostgreSQL (1GB RAM)
├─ 1x Managed Redis (256MB)
├─ 2x Celery Workers (AI + Background jobs)
├─ 1x Object Storage (S3/R2)
└─ CDN (Cloudflare free tier)

Estimated cost: $60-100/month
```

### 20.2 Infrastructure (Phase 4-5)

```
Provider: AWS

Phase 4-5 (10k-500k users):
├─ 3x API Servers (ECS/Fargate, auto-scale)
├─ 1x Managed PostgreSQL (4GB RAM, read replica)
├─ 1x Managed ElastiCache Redis (1GB)
├─ 3x Celery Workers (auto-scale)
├─ S3 + CloudFront
├─ Route 53 (DNS)
├─ WAF + Shield
└─ OpenAI API (LLM usage)

Estimated cost: $400-1,000/month (incl. AI costs)
```

### 20.3 Docker Setup

```dockerfile
# Dockerfile
FROM python:3.12-slim AS builder

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Application
FROM python:3.12-slim
WORKDIR /app

# Copy installed packages
COPY --from=builder /install /usr/local

# Copy application
COPY . .

# Create non-root user
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Start with uvicorn
CMD ["uvicorn", "ironlog.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

```yaml
# docker-compose.yml (development)
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:pass@db:5432/ironlog
      - REDIS_URL=redis://redis:6379/0
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - JWT_SECRET=${JWT_SECRET}
    depends_on:
      - db
      - redis
    volumes:
      - .:/app
    command: uvicorn ironlog.main:app --reload --host 0.0.0.0

  worker:
    build: .
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:pass@db:5432/ironlog
      - REDIS_URL=redis://redis:6379/0
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    depends_on:
      - db
      - redis
    command: celery -A ironlog.celery_app worker --loglevel=info --concurrency=4

  beat:
    build: .
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:pass@db:5432/ironlog
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
    command: celery -A ironlog.celery_app beat --loglevel=info

  db:
    image: postgres:16-alpine
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=pass
      - POSTGRES_DB=ironlog
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    volumes:
      - redisdata:/data
    ports:
      - "6379:6379"

volumes:
  pgdata:
  redisdata:
```

### 20.4 Python Dependencies

```txt
# requirements.txt
# ── Core ──
fastapi==0.115.6
uvicorn[standard]==0.34.0
pydantic==2.10.4
pydantic-settings==2.7.0
sqlalchemy[asyncio]==2.0.36
asyncpg==0.30.0
alembic==1.14.1

# ── Auth ──
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.20

# ── Cache & Queue ──
redis==5.2.1
celery==5.4.0

# ── Storage ──
boto3==1.35.99

# ── AI/ML ──
openai==1.59.8
scikit-learn==1.6.1
xgboost==2.1.3
numpy==2.2.1

# ── Monitoring ──
structlog==24.4.0
sentry-sdk[fastapi]==2.20.0
prometheus-fastapi-instrumentator==7.0.2

# ── Email ──
resend==2.4.0

# ── Rate Limiting ──
slowapi==0.1.9

# ── Utilities ──
httpx==0.28.1
python-dateutil==2.9.0
```

### 20.5 Environment Variables

```bash
# Server
NODE_ENV=production           →  APP_ENV=production
PORT=3000                     →  PORT=8000
API_VERSION=v1

# Database
DATABASE_URL=postgresql://user:pass@host:5432/ironlog
DATABASE_URL_ASYNC=postgresql+asyncpg://user:pass@host:5432/ironlog

# Redis
REDIS_URL=redis://host:6379/0

# Auth
JWT_SECRET=super-secret-key
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_REFRESH_TOKEN_EXPIRE_DAYS=30

# AI
OPENAI_API_KEY=sk-xxx
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# Storage
S3_BUCKET=ironlog-files
S3_REGION=us-east-1
AWS_ACCESS_KEY_ID=xxx
AWS_SECRET_ACCESS_KEY=xxx

# Email (Resend)
RESEND_API_KEY=re_xxx
EMAIL_FROM=noreply@ironlog.app

# Monitoring
SENTRY_DSN=https://xxx@sentry.io/xxx

# Celery
CELERY_BROKER_URL=redis://host:6379/1
CELERY_RESULT_BACKEND=redis://host:6379/2
```

### 20.6 CI/CD Pipeline

```yaml
# .github/workflows/deploy.yml
name: Deploy API

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_PASSWORD: test
        ports:
          - 5432:5432
      redis:
        image: redis:7-alpine
        ports:
          - 6379:6379
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -r requirements.txt
      - run: pip install ruff pytest pytest-asyncio pytest-cov
      - run: ruff check .
      - run: pytest --cov=ironlog --cov-report=xml
      - run: safety check

  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t ironlog-api .
      - run: docker push registry.ironlog.app/ironlog-api:latest
      - run: ssh deploy@server "docker pull && docker-compose up -d api worker beat"
```

---

## 21. SCALABILITY PLAN

### 21.1 Growth Trajectory

```
┌─────────────────────────────────────────────────────────────┐
│ 0 → 1,000 users                                             │
│ ───────────────────────                                     │
│ • Single FastAPI server + managed DB                        │
│ • Basic caching (Redis)                                     │
│ • 2 Celery workers (AI + background)                        │
│ • Cost: ~$60/month                                          │
├─────────────────────────────────────────────────────────────┤
│ 1,000 → 10,000 users                                        │
│ ────────────────────────                                    │
│ • 2 API servers behind load balancer                        │
│ • Read replicas for DB                                      │
│ • CDN for static + API responses                            │
│ • 3 Celery workers                                          │
│ • Cost: ~$200/month                                         │
├─────────────────────────────────────────────────────────────┤
│ 10,000 → 100,000 users                                      │
│ ──────────────────────────────────                          │
│ • Container orchestration (ECS/Fargate)                     │
│ • Auto-scaling (3-10 instances)                             │
│ • DB read replicas + connection pooling (PgBouncer)         │
│ • Redis cluster                                             │
│ • 5 Celery workers (auto-scale)                             │
│ • Cost: ~$800/month                                         │
├─────────────────────────────────────────────────────────────┤
│ 100,000 → 1,000,000 users                                   │
│ ────────────────────────────────────                        │
│ • Multi-region deployment                                   │
│ • Database sharding (by user_id)                            │
│ • Edge computing (Cloudflare Workers)                       │
│ • Event-driven architecture (Kafka)                        │
│ • Separate ML service (GPU instances)                       │
│ • Cost: ~$5,000/month                                       │
└─────────────────────────────────────────────────────────────┘
```

### 21.2 Bottleneck Anticipation

| Bottleneck | When | Solution |
|------------|------|----------|
| Single server CPU | ~5k users | Add second server + LB |
| DB connections | ~10k users | PgBouncer connection pooling |
| DB read load | ~20k users | Read replicas |
| Cache memory | ~50k users | Redis cluster |
| Celery queue depth | ~30k users | Scale workers |
| File storage | ~100k users | CDN + lifecycle policies |
| AI API costs | Always | Cache suggestions, batch processing |
| LLM latency | ~50k users | Streaming responses, local fallback |

### 21.3 Database Scaling

```
Phase 1: Single PostgreSQL (up to 10k users)
    ↓
Phase 2: Read Replicas + PgBouncer (10k-100k users)
    ↓
Phase 3: Connection Pooling + Partitioning (100k-500k)
    ↓
Phase 4: Horizontal Sharding (500k+ users)
```

### 21.4 AI Scaling Strategy

```
Phase 1: OpenAI API calls (pay-per-use)
    ↓
Phase 2: Cache LLM responses (24h TTL for insights)
    ↓
Phase 3: Fine-tune smaller model (reduce cost 10x)
    ↓
Phase 4: Self-hosted model (vLLM on GPU, zero API cost)
```

---

## 📎 APPENDIX

### A. FastAPI Project Structure

```
ironlog-api/
├── alembic/
│   ├── env.py
│   └── versions/
│       ├── 001_initial.py
│       ├── 002_add_professionals.py
│       └── 003_add_ai_tables.py
│
├── ironlog/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app entry point
│   ├── config.py               # Pydantic settings
│   ├── celery_app.py           # Celery configuration
│   │
│   ├── core/
│   │   ├── security.py         # JWT, password hashing
│   │   ├── dependencies.py     # Common FastAPI dependencies
│   │   └── exceptions.py       # Custom exception handlers
│   │
│   ├── models/                 # SQLAlchemy models
│   │   ├── user.py
│   │   ├── exercise.py
│   │   ├── workout.py
│   │   ├── gamification.py
│   │   ├── professional.py
│   │   └── ai.py
│   │
│   ├── schemas/                # Pydantic schemas
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── workout.py
│   │   ├── ai.py
│   │   └── response.py
│   │
│   ├── routers/                # FastAPI route handlers
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── sync.py
│   │   ├── workouts.py
│   │   ├── exercises.py
│   │   ├── gamification.py
│   │   ├── premium.py
│   │   ├── analytics.py
│   │   ├── ai.py
│   │   ├── social.py
│   │   └── marketplace.py
│   │
│   ├── services/               # Business logic
│   │   ├── auth_service.py
│   │   ├── sync_service.py
│   │   ├── cache.py
│   │   ├── notification.py
│   │   └── export.py
│   │
│   ├── ai_engine/              # AI/ML engine
│   │   ├── progression.py      # XGBoost model
│   │   ├── plateau.py          # Isolation Forest
│   │   ├── llm_service.py      # OpenAI integration
│   │   ├── form_check.py       # MediaPipe (future)
│   │   └── prompts.py          # LLM prompt templates
│   │
│   ├── middleware/
│   │   ├── rate_limit.py
│   │   └── security.py
│   │
│   └── websockets/
│       └── manager.py
│
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_sync.py
│   ├── test_ai_progression.py
│   └── test_celery_tasks.py
│
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

### B. Database Migration Strategy

```
Versioning: Alembic
Strategy: Forward-only migrations
Rollback: Manual (rarely needed)

Migration naming:
  001_initial.py
  002_add_professionals.py
  003_add_ai_tables.py
  004_add_vector_extension.py
```

### C. API Versioning Policy

```
URL-based: /api/v1/, /api/v2/

Version bump when:
• Breaking change to response schema
• Removing a field
• Changing field type
• Adding required field to request

Never bump for:
• Adding optional field
• Adding new endpoint
• Bug fixes

Deprecation policy:
• Old version supported for 6 months after new version release
• Deprecation header sent in responses
• Documentation updated
```

### D. Webhook Events (for integrations)

```
user.created
user.updated
workout.completed
achievement.unlocked
streak.updated
subscription.activated
subscription.cancelled
subscription.expired
professional.contracted
consultation.message_sent
export.completed
```

### E. OpenAPI Auto-Documentation

```
FastAPI generates OpenAPI 3.0 automatically.

• Swagger UI:  https://api.ironlog.app/docs
• ReDoc:       https://api.ironlog.app/redoc
• JSON spec:   https://api.ironlog.app/openapi.json

All endpoints are documented with request/response schemas,
examples, and error codes.
```

---

**Document Version:** 2.0 (Python + FastAPI + AI Integration)  
**Last Updated:** 2026-04-06  
**Author:** IronLog Architecture Team  
**Status:** Ready for Development
