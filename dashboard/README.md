# IronLog Dashboard — Web

Dashboard web para gestão de academias (multi-tenant + RBAC).

## Stack

- **Vite + React 18 + TypeScript**
- **TanStack Query v5** — estado remoto
- **Zustand v5** — estado local (auth, tenant)
- **React Router v6** — routing
- **Tailwind CSS** — estilização
- **Recharts** — charts
- **Axios** — HTTP client com interceptors (auth + tenant)
- **Nginx** — production serving (Docker)

## Quick Start

### Desenvolvimento Local

```bash
# 1. Inicia infra (Postgres + Redis)
cd ../api && docker compose up -d postgres redis

# 2. Roda API localmente
cd ../api && source venv/bin/activate
uvicorn app.main:app --reload --port 9500

# 3. Instala e roda o dashboard
cd ../dashboard
npm install
npm run dev        # http://localhost:3000 (proxy → API :9500)
```

### Docker (Stack Completa)

```bash
cd api
docker compose --env-file .env.development up -d
# API:    http://localhost:9500
# Dashboard: http://localhost:3000
```

### Build Produção

```bash
cd dashboard
npm install
npm run build      # Gera dist/
# Ou via Docker:
cd ../api
docker compose --env-file .env.production build dashboard
docker compose --env-file .env.production up -d dashboard
```

## Módulos por Sprint

| Sprint | Módulo | Rota | Status |
|--------|--------|------|--------|
| S1 | Auth (login) | `/login` | ✅ |
| S1 | Overview (KPIs) | `/overview` | ✅ |
| S1 | Members (list/edit) | `/members` | ✅ |
| S2 | Overview + charts | `/overview` | ✅ Recharts (volume semanal) |
| S2 | Members + stats | `/members` | ✅ (total workouts, last workout, role filter) |
| S3 | Ranking (weekly/monthly) | `/ranking` | ✅ (cap 50k, opt-in) |
| S3 | Moderação | `/moderation` | ✅ (report queue, resolve/dismiss) |
| S3 | Preferências Sociais | `/preferences` | ✅ (ranking + share opt-in toggles) |
| S4 | Central LGPD | `/privacy` | ✅ (create, list, process privacy requests) |
| S4 | Auditoria | `/audit` | ✅ (immutable audit log viewer) |
| S5 | Agenda (Slots) | `/agenda` | ✅ (consultation slots list) |
| S5 | No-Show | `/noshow` | ✅ (attendance rate, pie chart, stats) |
| S6 | Error Boundary | global | ✅ (graceful error recovery) |
| S6 | Sidebar sections | global | ✅ (Gestão, Social, Compliance, Agenda) |
| S7 | Exercícios | `/exercises` | ✅ (CRUD + filtros) |
| S7 | Grupos Musculares | `/muscle-groups` | ✅ (CRUD) |
| S8 | Templates | `/templates`, `/templates/manage` | ✅ (biblioteca IA + admin) |
| S9 | Gamificação | `/gamification` | ✅ (conquistas, XP rules, desafios) |
| S10 | Branding, Referrals, Premium | `/branding`, `/referrals`, `/premium` | ✅ |
| S11 | Settings, Métricas, Permissões | `/settings`, `/metrics`, `/permissions` | ✅ |
| Ops | Consultorias, Marketplace, Social, Compliance, Qualidade | `/consultations-ops`, `/marketplace-ops`, `/social-ops`, `/compliance-ops`, `/data-quality` | ✅ |

## Navegação

```
┌─ IronLog Dashboard ──────────────────────────┐
│                                              │
│ Gestão                                       │
│  ├─ Overview          (KPIs + volume chart) │
│  └─ Members           (list + edit + stats) │
│                                              │
│ Social                                       │
│  ├─ Ranking           (weekly/monthly)      │
│  ├─ Moderação         (report queue)        │
│  └─ Preferências      (opt-in toggles)      │
│                                              │
│ Compliance                                   │
│  ├─ LGPD              (privacy requests)    │
│  └─ Auditoria         (audit trail)         │
│                                              │
│ Agenda                                       │
│  ├─ Slots             (consultation list)   │
│  └─ No-Show           (attendance metrics)  │
│                                              │
└──────────────────────────────────────────────┘
```

## API Proxy

- **Dev (Vite):** `/api` → `http://localhost:9500`
- **Prod (Nginx):** `/api` → `http://api:8000` (Docker internal)

## Docker Files

| Arquivo | Propósito |
|---------|-----------|
| `Dockerfile` | Multi-stage: node:22 build → nginx:1.27 serve |
| `nginx.conf` | SPA fallback, /api proxy, gzip, security headers |
| `.dockerignore` | Exclui node_modules, dist, logs |

## Sprint Checklist

### S1 ✅ Multi-tenant + RBAC
- [x] Models: `GymModel`, `GymMembershipModel`, `PermissionModel`
- [x] Tenant middleware (`require_tenant`, `require_permission`)
- [x] Gym CRUD + member list/edit
- [x] Tenant switcher UI
- [x] Cross-tenant isolation tests

### S2 ✅ Enhanced Overview + Members
- [x] Overview with weekly volume chart (Recharts)
- [x] Members with workout stats + role filter

### S3 ✅ Ranking + Moderation
- [x] Social preferences model + opt-in/out endpoints
- [x] Leaderboard (weekly/monthly, cap 50k, opt-in only)
- [x] Content reports + moderation queue
- [x] Frontend: Ranking, Moderation, Preferences modules

### S4 ✅ LGPD Compliance
- [x] Privacy requests (create, list, process with SLA tracking)
- [x] Audit log (immutable trail)
- [x] Frontend: Privacy center + audit viewer

### S5 ✅ Agenda + No-Show
- [x] Consultation slots list (reuses Phase 5 models)
- [x] Consultation stats (total, booked, cancelled, no-show rate, upcoming)
- [x] Frontend: Agenda + No-Show dashboard with pie chart

### S6 ✅ Piloto + Hardening
- [x] Error boundary (global)
- [x] Sidebar with sections
- [x] Dockerfile + nginx.conf
- [x] docker-compose integration
- [x] E2E smoke base (Playwright `tests/e2e/auth-smoke.spec.ts`)
- [x] Runbook de rollout (`ROLLOUT_RUNBOOK.md`)
- [ ] E2E staging com API real
