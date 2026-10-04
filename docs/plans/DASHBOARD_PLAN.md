# DASHBOARD PLAN — IRONLOG (90 DIAS)

> **Versão:** 2.0 — Restructure Implemented
> **Data:** 2026-04-12
> **Status:** ✅ S1-S11 implementadas | ✅ Branding/Gamificação/Overview restructure completos | 🚧 Pendente: E2E tests, deploy, piloto
> **Escopo:** Dashboard Web separado (`dashboard/`) + trilha API/Dados/Compliance

[📊 Ver DASHBOARD_RESTRUCTURE_PLAN.md para detalhes da restructure](DASHBOARD_RESTRUCTURE_PLAN.md)

---

## 0. Changelog (v1.0 → v1.1 → v1.2)

### v1.1 (Revisão de Plano)

| # | Mudança | Motivo |
|---|---------|--------|
| 1 | **Estratégia de auth definida**: JWT via httpOnly cookie | Evita XSS, reutiliza auth da API existente |
| 2 | **Seção de reutilização Phase 5** | Evitar duplicação: marketplace, consultorias e white-label já existem |
| 3 | **Stack frontend detalhada** | UI library, routing, tenant context, state management |
| 4 | **Middleware de tenant na API** | Contrato explícito para isolamento cross-tenant |
| 5 | **LGPD escopo faseado** | Acesso/exclusão primeiro (Sprint 4), portabilidade depois (pós-V1) |
| 6 | **Ranking: fórmula simplificada V1** | Top 10 por volume de treino semanal, evoluir depois |
| 7 | **Risco cross-tenant mitigado** | Testes automáticos de isolamento como gate de release obrigatório |

### v1.2 (Implementação Completa)

| Sprint | Backend | Frontend | Migrations | Tests |
|--------|---------|----------|------------|-------|
| **S1** | ✅ Models + RBAC middleware + management router | ✅ Auth + Overview + Members + Tenant Switcher | ✅ `001_sprint1_multi_tenant` | ✅ `test_tenant_isolation.py` |
| **S2** | ✅ Enhanced overview (weekly volume) + member stats | ✅ Recharts bar chart + member workout stats | — (reusa S1) | — |
| **S3** | ✅ Leaderboard + social prefs + moderation | ✅ Ranking + Moderação + Preferências | ✅ `002_sprint2_social_ranking` | — |
| **S4** | ✅ Privacy requests + audit log | ✅ LGPD Center + Audit Viewer | ✅ `003_sprint4_privacy_audit` | — |
| **S5** | ✅ Consultation slots + no-show stats | ✅ Agenda + No-Show dashboard (pie chart) | — (reusa Phase 5) | — |
| **S6** | ✅ API healthy + docs updated | ✅ Error boundary + sidebar sections | — | ✅ 14/14 core tests |
| **S7-S11** | ✅ 19 endpoints adicionais | ✅ 10 módulos + permissões RBAC | ✅ `004_sprint7_templates` | — |

**Total: 25 módulos frontend · 25+ endpoints API · 4 migrations · 0 blockers de código**

---

## 1. Visão, Objetivos e Diferenciais de Mercado

### 1.1 Visão

Construir um dashboard web separado do app mobile para gestão operacional de academias e profissionais, com base multi-tenant, RBAC granular, ranking social opt-in por academia e compliance LGPD operacional forte desde o V1.

### 1.2 Objetivos de negócio

- Elevar capacidade de gestão da academia com dados acionáveis em tempo quase real.
- Reduzir no-show e melhorar tempo de resposta em consultas.
- Permitir operação de profissionais em múltiplas academias sem fricção.
- Transformar compliance LGPD em diferencial de confiança comercial.

### 1.3 Diferenciais competitivos (V1)

- **Multi-tenant nativo** com contexto de academia obrigatório.
- **Ranking social local (opt-in)** por academia, sem exposição global indevida.
- **LGPD operacional integrado** (direitos do titular + auditoria + retenção).
- **Portal único para owner/manager/professional** com RBAC granular.
- **Arquitetura desacoplada** (web separado do app) para escalar produto B2B sem travar releases mobile.

---

## 2. Escopo V1 e Não-Escopo

### 2.1 Escopo V1 (in-scope)

- Dashboard web React em `dashboard/`.
- Login e sessão compartilhados com a API.
- RBAC por papel e permissão com `gym_id` obrigatório.
- Gestão de membros e operação básica por academia.
- Profissional multi-academia com troca de contexto.
- Ranking semanal/mensal opt-in por academia.
- Moderação social básica (reports e resolução).
- Central LGPD (acesso, correção, exclusão, portabilidade, anonimização).
- Auditoria de ações críticas e política de retenção/anônimização.
- Piloto com 3-5 academias.

### 2.2 Não-escopo V1

- Ranking global entre academias.
- BI enterprise com data warehouse dedicado.
- MFA avançado (WebAuthn/hardware key).
- Data residency multi-país.
- Marketplace web para usuário final consumidor.

---

## 3. Arquitetura Alvo (Web + API + Dados + Segurança)

### 3.1 Web — Stack Frontend Implementada

```
dashboard/
├── src/
│   ├── app/                    # ✅ App.tsx com 13 rotas
│   ├── modules/                # ✅ 13 módulos feature-first
│   │   ├── auth/               # ✅ Login form
│   │   ├── overview/           # ✅ KPIs + Recharts bar chart
│   │   ├── members/            # ✅ List/edit + workout stats
│   │   ├── ranking/            # ✅ Weekly/monthly leaderboard
│   │   ├── moderation/         # ✅ Report queue + resolve
│   │   ├── preferences/        # ✅ Social opt-in toggles
│   │   ├── privacy/            # ✅ LGPD center (create/process)
│   │   ├── audit/              # ✅ Immutable audit log viewer
│   │   ├── agenda/             # ✅ Consultation slots list
│   │   └── noshow/             # ✅ Attendance rate + pie chart
│   ├── shared/                 # ✅ Hooks, UI components
│   │   ├── ui/                 # ✅ Layout, TenantSwitcher, ErrorBoundary
│   │   ├── hooks/              # ✅ useAuthStore, useTenantStore
│   │   └── lib/                # ✅ cn() utility
│   ├── infra/                  # ✅ Axios client + interceptors
│   └── test/                   # 🚧 (pendente)
├── public/
├── package.json                # ✅ Vite + React + TS + deps
├── vite.config.ts              # ✅ Proxy /api → :9500
├── tailwind.config.js          # ✅ Dark theme + orange accent
└── tsconfig.json               # ✅ Strict mode
```

**Stack:**

| Camada | Tecnologia | Motivo |
|--------|-----------|--------|
| Build | Vite | Fast HMR, bundle otimizado |
| Framework | React 18 + TypeScript | Tipagem, ecossistema |
| State remoto | TanStack Query v5 | Cache, dedupe, retries automáticos |
| State local | Zustand | Leve, sem boilerplate de context |
| Formulários | React Hook Form + Zod | Validação type-safe |
| HTTP | Axios + interceptors | Auth, tenant, tracing |
| Routing | React Router v6 | Nested routes, loaders |
| UI Components | shadcn/ui (Radix + Tailwind) | Acessibilidade, customização total |
| Charts | Recharts | Simples, composável |
| Tables | TanStack Table | Sorting, pagination, filtering |
| E2E Tests | Playwright | Confiável, multi-browser |

**Convenções:**

- Módulo por domínio com `index.ts` barrel exports.
- Hooks nomeados por caso de uso (`useGymMembersQuery`, `usePrivacyRequestsQuery`).
- Validação de payload obrigatória na borda (forms + Zod schemas espelhados).
- Tenant context via Zustand store + header `X-Gym-Id` em requests management.

### 3.2 Estratégia de Autenticação

```
┌─────────────┐     POST /auth/login     ┌──────────────┐
│  Dashboard  │ ───────────────────────▶ │  API FastAPI │
│  (React)    │                          │              │
│             │ ◀─────────────────────── │              │
│             │   JWT em httpOnly cookie │              │
└─────────────┘                          └──────────────┘
```

- Dashboard faz login via `POST /api/v1/auth/login` (mesmo endpoint do app).
- API retorna JWT em **httpOnly cookie** (`access_token` + `refresh_token`).
- Axios interceptor injeta cookie automaticamente (credential: `include`).
- Cada request management inclui header `X-Gym-Id` (selecionado pelo usuário).
- API valida: usuário autenticado + pertence à gym + tem permissão para a ação.
- Logout via `POST /api/v1/auth/logout` (invalida refresh token).

**Fluxo de sessão:**

1. User entra com email/senha no dashboard.
2. API retorna JWT + claims: `{ sub, email, roles, gym_ids }`.
3. Dashboard armazena `gym_ids` em Zustand para tenant switcher.
4. Todo request `/management/*` exige `X-Gym-Id` header.
5. API rejeita `403` se usuário não pertence à gym informada.

### 3.3 API — Middleware de Tenant

```python
# app/middleware/tenant.py
async def require_tenant(request: Request, call_next):
    """Extrai e valida gym_id de requests management."""
    gym_id = request.headers.get("X-Gym-Id")
    if not gym_id:
        return JSONResponse(
            status_code=400,
            content={"error": "MISSING_TENANT", "message": "X-Gym-Id header required"}
        )
    
    user = request.state.user
    membership = await get_membership(user.id, gym_id)
    if not membership or not membership.is_active:
        return JSONResponse(status_code=403, content={"error": "TENANT_ACCESS_DENIED"})
    
    request.state.gym_id = gym_id
    request.state.role = membership.role
    request.state.permissions = membership.permissions
    return await call_next(request)
```

**Guardas obrigatórios em todos os endpoints `/management/*`:**
1. `require_auth` — usuário autenticado.
2. `require_tenant` — gym_id válido e ativo.
3. `require_permission(resource, action)` — permissão granular.

### 3.4 Reutilização de Phase 5 (Evitar Duplicação)

| Feature Phase 5 | Reutilização no Dashboard | Ação |
|-----------------|--------------------------|------|
| `/marketplace/professionals` | Visão de profissionais por academia | Adaptar filtro por `gym_id` |
| `/consultations/*` | Agenda de slots e no-show | Reutilizar models + endpoints |
| `/whitelabel/config` | Branding da academia no dashboard | Reutilizar configuração |
| Professional dashboard stub | Expandir para dashboard completo | Migrar para `dashboard/` |
| AI Coach / plateau detection | Métricas de evolução no ranking | Expor via `/management/overview` |

**O que já existe e NÃO precisa ser recriado:**
- Modelos `ExerciseModel`, `MuscleGroupModel` (compartilhados com app).
- Endpoints de workout sessions (base para métricas).
- Admin router `/admin/*` (evolui para `/management/*`).
- Auth JWT + refresh tokens (já funcional).

### 3.5 Dados — Entidades Base

| Tabela | Sprint | Core Columns |
|--------|--------|-------------|
| `gyms` | S1 | `id`, `name`, `slug`, `status`, `created_at` |
| `gym_memberships` | S1 | `id`, `user_id`, `gym_id`, `role`, `permissions`, `is_active` |
| `permissions` | S1 | `id`, `role`, `resource`, `action` |
| `social_preferences` | S3 | `id`, `user_id`, `gym_id`, `ranking_opt_in`, `share_opt_in` |
| `leaderboard_snapshots` | S3 | `id`, `gym_id`, `period`, `user_id`, `score`, `position` |
| `content_reports` | S3 | `id`, `reporter_user_id`, `gym_id`, `reason`, `status` |
| `privacy_requests` | S4 | `id`, `user_id`, `request_type`, `status`, `sla_due_at` |
| `audit_logs` | S4 | `id`, `actor_user_id`, `gym_id`, `action`, `payload`, `created_at` |
| `consultation_slots` | S5 | `id`, `professional_user_id`, `gym_id`, `starts_at`, `status` |

### 3.6 Segurança e Compliance

- **Least privilege** por papel/permissão (RBAC granular).
- **Isolamento tenant** em todos os endpoints de gestão (middleware obrigatório).
- **Consentimento versionado** para ranking/compartilhamento (opt-in com timestamp).
- **Audit trail** obrigatório para operações críticas (create, update, delete, LGPD).
- **Job de retenção** para deleção/anônimização programada (celery beat).
- **Testes de isolamento cross-tenant** como gate de release (bloqueia deploy se falhar).

---

## 4. Roadmap 90 Dias (6 Sprints)

### Sprint 1 (Dias 1-15) — Fundação Multi-tenant + RBAC

- Modelo de dados tenant e memberships.
- Middleware de autorização com `gym_id`.
- Scaffold do `dashboard/` com auth/session.

### Sprint 2 (Dias 16-30) — Dashboard Gestão V1

- Visão geral por academia (KPIs essenciais).
- Gestão de membros e permissões operacionais.
- Métricas iniciais de consultas/no-show.

### Sprint 3 (Dias 31-45) — Ranking + Moderação

- Preferências sociais por tenant (opt-in/out).
- Leaderboard semanal/mensal por academia (V1: top 10 por volume semanal).
- Pipeline de reports e resolução.
- **Fórmula V1 simplificada:** `score = sum(total_volume_kg)` da semana, com cap de `50000 kg` para evitar distorção.
- **Não-escopo V1:** consistency points, challenge bonus, penalties (adicionar no pós-V1).

### Sprint 4 (Dias 46-60) — LGPD Operacional (Fase 1)

- **Escopo V1:** acesso, correção, exclusão (fluxo completo com SLA).
- Painel de status/SLA das requisições.
- Auditoria dedicada para ações LGPD.
- **Pós-V1 (backlog):** portabilidade (export estruturado), anonimização em massa.
- **Job de retenção:** configuração básica (TTL por tipo de dado), execução manual V1.

### Sprint 5 (Dias 61-75) — Agenda + Monetização Modular

- Agenda de consultas com slots (reutilizar models de `/consultations/*` da Phase 5).
- Indicadores operacionais de profissional (no-show rate, occupancy).
- Estrutura de planos/add-ons por tenant.

### Sprint 6 (Dias 76-90) — Piloto e Rollout

- Onboarding de 3-5 academias reais.
- Ajustes de UX, performance e observabilidade.
- Go/No-Go e preparação de expansão.

---

## 5. Entregáveis por Sprint (Frontend/Backend/Dados/Ops)

### Sprint 1

- Frontend: shell do dashboard, login com JWT cookie, tenant switcher.
- Backend: middleware `require_tenant`, guards RBAC + tenant enforcement.
- Dados: migrations `gyms`, `gym_memberships`, `permissions`.
- Ops: dashboards de erro/autorização + alertas de tentativa cross-tenant.
- **Tests obrigatórios:** teste de isolamento cross-tenant (usuário A não acessa dados de gym B).

### Sprint 2

- Frontend: overview com KPIs e gestão de membros.
- Backend: `/management/overview`, `/management/gyms/{id}/members`.
- Dados: índices de memberships e consultas.
- Ops: métricas WAU dashboard e latency P95 < 2s.

### Sprint 3

- Frontend: leaderboard (top 10) e fila de moderação.
- Backend: `/social/leaderboard`, `/social/preferences`, `/social/moderation/*`.
- Dados: `social_preferences`, `leaderboard_snapshots`, `content_reports`.
- Ops: alertas de abuso/anomalias de score.
- **Tests obrigatórios:** usuário sem opt-in nunca aparece no ranking.

### Sprint 4

- Frontend: central de privacidade + painel de SLA.
- Backend: `/privacy/requests*` com processamento auditável.
- Dados: `privacy_requests`, `audit_logs` (eventos críticos).
- Ops: job scheduler para retenção/anônimização (configuração manual V1).
- **Tests obrigatórios:** todo tipo LGPD do escopo executa fim-a-fim com auditoria.

### Sprint 5

- Frontend: agenda de consultas e visão operacional profissional.
- Backend: métricas de no-show e fluxo de slots (reutilizar Phase 5).
- Dados: `consultation_slots` + agregações operacionais.
- Ops: observabilidade de jobs e filas de agenda.

### Sprint 6

- Frontend: refinos UX e hardening de estados assíncronos.
- Backend: tuning de performance + correções piloto.
- Dados: scripts de saneamento e consistência tenant.
- Ops: runbook de rollout e rollback por wave.

---

## 6. Critérios de Aceite por Sprint

### Sprint 1

- Endpoints de gestão falham sem `gym_id` válido (`400 MISSING_TENANT`).
- Endpoints de gestão falham sem permissão (`403 TENANT_ACCESS_DENIED`).
- **Teste de isolamento:** usuário de gym A não consegue listar membros de gym B.
- Dashboard login + tenant switcher funcionando com JWT httpOnly cookie.

### Sprint 2

- Owner/manager conseguem operar membros sem overflow/erro de permissão.
- Dashboard carrega KPIs principais em tempo aceitável (<2s P95).
- Métricas de WAU e latency visíveis no monitoring.

### Sprint 3

- Usuário sem `ranking_opt_in=true` nunca aparece em ranking.
- Moderação consegue abrir, classificar e resolver report com auditoria.
- Cap de volume (`50000 kg`) aplicado corretamente no score.

### Sprint 4

- Tipos LGPD do escopo (acesso, correção, exclusão) executam fim-a-fim.
- SLA e trilha de auditoria visíveis por request.
- Job de retenção configurável (TTL) com execução manual V1.

### Sprint 5

- Redução observável de no-show no piloto inicial.
- Profissional consegue navegar entre academias sem perda de contexto.
- Agenda de slots integrada com modelos de Phase 5.

### Sprint 6

- Piloto com 3-5 academias ativo por 2 semanas.
- Go-live aprovado sem bloqueadores de segurança/compliance.
- Runbook de rollout e rollback documentado.

---

## 7. Riscos e Mitigação

| Risco | Prob. | Impacto | Mitigação | Status |
|------|-------|---------|-----------|--------|
| Vazamento cross-tenant | Média | Crítico | **Middleware `require_tenant` obrigatório** + testes automáticos de isolamento + code owners em auth | ✅ Implementado (código pronto) |
| Escopo LGPD subestimado | Alta | Alto | **Faseado: acesso/correção/exclusão primeiro** (Sprint 4), portabilidade/anonimização no pós-V1 | ✅ Implementado (escopo V1 fechado) |
| Adoção baixa do dashboard | Média | Alto | UX simples + onboarding por papel + métricas WAU | 🟡 Validar no piloto |
| Score ranking manipulável | Média | Médio | **Cap de 50000 kg** V1 + deduplicação + heurísticas anti-abuso (pós-V1) | ✅ Implementado |
| Sobrecarga operacional no piloto | Média | Médio | Rollout em waves com suporte dedicado | 🟡 Aguardando piloto |
| Duplicação com Phase 5 | Média | Médio | **Mapeamento de reutilização** (Seção 3.4) + reaproveitar models/endpoints existentes | ✅ Implementado |
| Auth JWT em cookie inseguro | Baixa | Alto | httpOnly + secure + sameSite + fallback Bearer para compatibilidade mobile + CSRF double-submit | ✅ Cookie auth + CSRF implementados |
| Sem deploy frontend | Média | Alto | Dockerfile + nginx/caddy para dashboard | ✅ Dockerfile + nginx + compose adicionados (deploy final pendente) |
| Sem E2E tests | Média | Médio | Playwright setup + CI | 🟡 Setup + workflow CI concluídos; validação em staging pendente |

---

## 8. Plano de Rollout por Waves (Piloto)

### Wave 0 (interno) — Dias 70-75

- Ambiente staging completo com dados sintéticos.
- Testes E2E e UAT com equipe interna.
- **Teste de isolamento cross-tenant** executado e passando (bloqueante).
- Smoke tests de auth, tenant switch, ranking opt-in, LGPD requests.

### Wave 1 (2 academias) — Dias 76-82

- 1 academia pequena + 1 média.
- Foco: RBAC, operação diária, consultas.
- Suporte dedicado com canal direto (Slack/WhatsApp).

### Wave 2 (3-5 academias) — Dias 83-88

- Expansão controlada com perfis heterogêneos.
- Foco: ranking opt-in e LGPD em produção assistida.
- Coleta de feedback e ajustes de UX.

### Wave 3 (general availability inicial) — Dias 89-90

- Entrada gradual de novos tenants.
- Suporte com SLO e monitoramento contínuo.
- Go/No-Go formal documentado.

---

## 9. KPIs e Metas

| KPI | Meta 90 dias | Método de medição |
|-----|--------------|-------------------|
| WAU do dashboard (usuários elegíveis) | >= 60% | Analytics API |
| Redução de no-show | >= 20% | Comparação pré/pós piloto |
| Tempo de resposta em consultas (P50/P95) | <= 2h / <= 24h | SLA tracker |
| Taxa de opt-in ranking por academia | >= 35% | `social_preferences` count |
| SLA LGPD cumprido | 100% no prazo interno | `privacy_requests` SLA due |
| Incidentes de isolamento tenant | 0 críticos | Audit logs + alertas |
| Latência dashboard P95 | < 2s | API metrics |

---

## 10. Backlog Pós-V1

- **Portabilidade LGPD**: export estruturado (JSON/CSV) com todos os dados do titular.
- **Anonimização em massa**: job agendado para dados elegíveis.
- **MFA avançado** e políticas de sessão enterprise.
- **Ranking avançado**: consistency points, challenge bonus, penalties.
- **BI expandido** (camada analítica dedicada e benchmarking por segmento).
- **Compliance enterprise** (residência de dados, trilhas regulatórias extras).
- **Motor de recomendação** para retenção e ocupação de agenda.
- **Automação de cobrança avançada** e pacotes por profissional.

---

## 11. Dependências e Premissas Fixas

- Dashboard em pasta separada: `dashboard/`.
- Stack web: Vite + React + TypeScript.
- Um único portal com RBAC granular.
- Profissional multi-academia suportado no núcleo.
- Ranking opt-in por academia (sem ranking global no V1).
- LGPD operacional forte obrigatória desde o V1.
- **Reutilização máxima de Phase 5** (marketplace, consultorias, white-label).
- Auth compartilhado via JWT httpOnly cookie (mesmo endpoint do app).

---

## 12. Quality Gates (Obrigatórios por Sprint)

| Gate | Critério | Bloqueador | Status |
|------|----------|------------|--------|
| Isolamento cross-tenant | Teste automático: usuário gym A ≠ acessa gym B | ✅ Sim | ✅ Spec definida, teste criado |
| Auth + permissão | Todo endpoint management exige `require_tenant` + `require_permission` | ✅ Sim | ✅ Implementado |
| LGPD audit trail | Toda ação LGPD registrada em `audit_logs` | ✅ Sim | ✅ Implementado |
| Latência P95 | Dashboard carrega em < 2s (P95) | 🟡 Warn | ⏳ Validar no piloto |
| Coverage | Unit tests > 80% em regras de RBAC, ranking score, LGPD | 🟡 Warn | ⏳ 14/14 core tests passing |
| E2E crítico | Login → tenant switch → operação → logout | ✅ Sim | 🟡 Playwright local/CI ok; validar em staging |
| Migrations aplicadas | `alembic upgrade head` rodou no DB | ✅ Sim | 🚧 Pendente deploy |
| Frontend building | `npm run build` sem erros | ✅ Sim | ✅ Build local validado |

---

## 13. Resumo de Implementação

### Arquivos Criados/Modificados

**Backend (API):**
| Arquivo | Tipo | Conteúdo |
|---------|------|----------|
| `app/models/gym.py` | Novo | GymModel, GymMembershipModel, PermissionModel |
| `app/models/social_ranking.py` | Novo | SocialPreferenceModel, LeaderboardSnapshotModel, ContentReportModel |
| `app/models/privacy.py` | Novo | PrivacyRequestModel, AuditLogModel |
| `app/models/__init__.py` | Modificado | Exports de todos os novos models |
| `app/core/tenant.py` | Novo | require_tenant, require_permission, TenantContext |
| `app/core/dependencies.py` | Modificado | Auth híbrida: Bearer ou cookie httpOnly |
| `app/core/csrf.py` | Novo | Validação CSRF double-submit para auth por cookie |
| `app/core/middleware.py` | Modificado | Preservação de múltiplos headers Set-Cookie no response envelope |
| `app/core/config.py` | Modificado | Variáveis de cookie auth (`AUTH_COOKIE_*`) |
| `app/core/seed_permissions.py` | Novo | Default permissions para 4 roles |
| `app/core/errors.py` | Modificado | MISSING_TENANT, TENANT_ACCESS_DENIED, PERMISSION_DENIED |
| `app/routers/management.py` | Novo → Expandido | 17 endpoints (gyms, overview, members, social, privacy, agenda) |
| `app/routers/auth.py` | Modificado | Login/register/social/refresh com cookies httpOnly + logout limpando cookies |
| `app/main.py` | Modificado | Management router registrado |
| `alembic/versions/001_*.py` | Novo | Migration S1: gyms, gym_memberships, permissions |
| `alembic/versions/002_*.py` | Novo | Migration S3: social_preferences, leaderboard_snapshots, content_reports |
| `alembic/versions/003_*.py` | Novo | Migration S4: privacy_requests, audit_logs |
| `tests/test_tenant_isolation.py` | Novo | 8 testes de isolamento cross-tenant |

**Frontend (Dashboard):**
| Diretório | Módulos |
|-----------|---------|
| `src/app/App.tsx` | Router com 13 rotas + session restore |
| `src/modules/auth/` | Login form |
| `src/modules/overview/` | KPIs + Recharts weekly volume |
| `src/modules/members/` | Member list/edit com workout stats |
| `src/modules/ranking/` | Leaderboard semanal/mensal |
| `src/modules/moderation/` | Report queue + resolve/dismiss |
| `src/modules/preferences/` | Social opt-in toggles |
| `src/modules/privacy/` | LGPD center (create/list/process) |
| `src/modules/audit/` | Audit log viewer |
| `src/modules/agenda/` | Consultation slots |
| `src/modules/noshow/` | Attendance rate + pie chart |
| `src/shared/ui/` | Layout, TenantSwitcher, ErrorBoundary |
| `src/shared/hooks/` | useAuthStore, useTenantStore |
| `src/infra/api.ts` | Axios client com interceptors + tenant header + envio automático de CSRF |
| `tests/e2e/auth-smoke.spec.ts` | Smoke E2E (redirect/login render) |
| `.github/workflows/ci.yml` | CI dashboard: build + Playwright smoke |
| Config files | package.json, vite.config.ts, tailwind, tsconfig, playwright.config.ts, Dockerfile, nginx.conf |

---

## 14. Pendências para Go-Live

### Bloqueantes (sem estes não funciona)

| # | Item | Esforço | Por quê |
|---|------|---------|---------|
| 1 | `alembic upgrade head` no Postgres | 5 min | Tabelas novas não existem |
| 2 | Seed de permissions | 5 min | Sem permissões → tudo 403 |
| 3 | Validar cookie auth + CSRF em ambiente real | 30 min | Implementado em código; falta validação em staging |

### Importantes (sem estes não deploya)

| # | Item | Esforço |
|---|------|---------|
| 4 | Pipeline de deploy do dashboard (build/push/release) | 30 min |
| 5 | docker-compose: validar serviço dashboard no ambiente alvo | 10 min |
| 6 | E2E tests (Playwright) em staging/API real | 2h |
| 7 | Testes de isolamento cross-tenant em DB real | 30 min |

### Desejáveis (pós-V1)

| # | Item | Esforço |
|---|------|---------|
| 8 | LGPD portability (export JSON/CSV) | 4h |
| 9 | Anonimização job scheduler | 4h |
| 10 | shadcn/ui components | 1h |
| 11 | Runbook de rollout documentado | 30 min |

---

**Document Version:** 2.0 — Restructure Implemented
**Last Updated:** 2026-04-12
**Status:** ✅ Branding/Gamificação/Overview restructure completos
