# 📊 IRONLOG — STATUS TRACKER

> Documento vivo de acompanhamento de progresso por fase.
>
> **Última atualização:** 2026-06-30 (seções de Monorepo e Branding revisadas via auditoria real de `git log`/`git branch -a`; demais seções datam de 2026-04-29)

---

## 🏁 Visão Geral

| Fase | Nome | Foco | Status | Progresso |
|------|------|------|--------|-----------|
| **Phase 1** | MVP | App + API + Admin + Infra | ✅ COMPLETA | 100% |
| **Phase 2** | Retention | Push, Tutorial, Share, PDF, Filtros | ✅ COMPLETA | 100% |
| **Phase 3** | Premium + Cloud | IAP, Backup, Stats Avançados | ✅ COMPLETA | 100% |
| **Phase 4** | Growth | Health/Fit, i18n, Comunidade | ✅ COMPLETA | 100% |
| **Phase 5** | MicroSaaS | Marketplace, IA, White-label | ✅ COMPLETA | 100% |

---

## 📈 Resumo de Progresso

```
Phase 1: ████████████████████ 100%
Phase 2: ████████████████████ 100%
Phase 3: ████████████████████ 100%
Phase 4: ████████████████████ 100%
Phase 5: ████████████████████ 100%
```

**Total do Projeto:** 100% completo (5 fases completas)

Trilha ativa:
- **Branding, White-Label & Gamificação**: implementação completa (API + Dashboard + App). Zero erros de compilação. Pendente: validação E2E e go-live.
- **Monorepo**: migração concluída (Abril 21, 2026). Três repositórios independentes unificados. CI/CD, GitFlow e CODEOWNERS configurados. Branch `develop` **já pushada** (commits até 2026-05-15). Pendentes: sincronizar `origin/main` (ainda parado em 2026-04-29), branch protection rules e piloto de CI/CD com PR de teste.

---

## 🚧 Trilha Ativa: Dashboard & Compliance (Go-live)

Status atual:
- Planejamento concluído em `DASHBOARD_PLAN.md`.
- Implementação em código concluída para S1-S11 (`dashboard/` + `/management/*` + `/social/*` + `/privacy/*`).
- Auth híbrida cookie/Bearer com CSRF implementada.
- Workflow CI base do dashboard (build + Playwright smoke) adicionado.
- Pendências de go-live: validação E2E em staging com API real, deploy e piloto.

Escopo alvo:
- dashboard separado em `dashboard/` (React + TypeScript);
- RBAC granular com isolamento por tenant (`gym_id`);
- ranking social opt-in por academia;
- central LGPD operacional com auditoria e retenção.

---

## ✅ Monorepo Migration (v1.8.0) — CONCLUÍDO

**Status:** Migração de código completa. Branch `develop` sincronizada com origin. Pendências operacionais restantes: `main`, branch protection e validação de CI/CD com PR real.

### O que foi feito (Abril 21, 2026)

| # | Item | Status |
|---|------|--------|
| 1 | Converter 3 repositórios independentes em monorepo unificado | ✅ |
| 2 | `.gitignore` unificado (Flutter + Python + Node.js) | ✅ |
| 3 | `docker-compose.yml` raiz consolidado (PostgreSQL + Redis + MinIO + API + Dashboard) | ✅ |
| 4 | `Makefile` global com atalhos comuns (`make dev`, `make test`, `make lint`) | ✅ |
| 5 | `.dockerignore` para otimizar builds | ✅ |
| 6 | `.env.example` com variáveis padronizadas | ✅ |
| 7 | CI/CD: `.github/workflows/ci-api.yml` (Lint + Test + Docker build) | ✅ |
| 8 | CI/CD: `.github/workflows/ci-app.yml` (Analyze + Test + Build AAB/IPA) | ✅ |
| 9 | CI/CD: `.github/workflows/ci-dashboard.yml` (Build + Lint + E2E + Docker build) | ✅ |
| 10 | `.github/CODEOWNERS` com reviewers definidos | ✅ |
| 11 | `WORKFLOW.md` — GitFlow, branches, commits, releases | ✅ |
| 12 | `CONTRIBUTING.md` — Guia de contribuição | ✅ |
| 13 | `MIGRATION_NOTES.md` — Registro da migração | ✅ |

### Pendências pós-migração

- [x] Criar branch `develop` e fazer push — concluído (commits até 2026-05-15, confirmado via `git branch -a`)
- [ ] Sincronizar `origin/main` com `develop` (preparar PR `develop` → `main`)
- [ ] Configurar branch protection rules no GitHub (ação manual — ver checklist em [`.claude/workflows/release.md`](.claude/workflows/release.md))
- [ ] Validar CI/CD com PR de teste
- [ ] Treinar team no novo fluxo

---

## 🔧 Hardening API — Migrations adicionais (pós-v1.7)

Duas migrations adicionadas fora do ciclo de hardening original:

| Migration | Revisão | Descrição |
|-----------|---------|-----------|
| `c4d04a4053cb_add_description_to_exercises` | `c4d04a4053cb` | Adiciona coluna `description TEXT` à tabela `exercises` (nullable, IF NOT EXISTS) |
| `c906a90433c4_add_is_superuser_to_users` | `c906a90433c4` | Adiciona coluna `is_superuser BOOLEAN DEFAULT false` à tabela `users` |

### Funcionalidades associadas

- **`is_superuser`**: permite que um usuário acesse qualquer gym sem membership (bypass de tenant isolation). Usado em `core/tenant.py` e `routers/management.py`. Configurável via novo script `app/scripts/grant_superadmin.py`.
- **`description`**: campo de texto opcional em `ExerciseModel`, exposto no modelo e disponível para futuras edições via dashboard.
- **Novos scripts** (`api/app/scripts/`):
  - `grant_superadmin.py` — concede role superadmin a um usuário por e-mail
  - `convert_legacy_to_global.py` — migra dados legados de exercícios/templates do usuário seed para modo global

---



**Status:** Entregue e estável.

Principais entregas:
- App Flutter base (onboarding, home, workouts, histórico, evolução, perfil, gamificação)
- API FastAPI (auth, usuários, exercícios, sync, admin, health)
- Infra (Docker, PostgreSQL, Redis, pipelines CI)

---

## ✅ Phase 2: Retention — COMPLETA

**Status:** Fechada em código com integração app-side concluída.

### Features concluídas

| # | Feature | Status | Evidência |
|---|---------|--------|-----------|
| 1 | Push Notifications | ✅ | `app/lib/core/services/notification_service.dart` + `notification_settings_screen.dart` |
| 2 | Onboarding Tutorial | ✅ | `app/lib/features/onboarding/presentation/screens/onboarding_tutorial.dart` + integração em `home_screen.dart` |
| 3 | Social Sharing | ✅ | `app/lib/core/services/workout_share_service.dart` |
| 4 | Advanced Charts | ✅ | `app/lib/features/home/presentation/widgets/weekly_volume_chart.dart` |
| 5 | Exportar PDF | ✅ | `app/lib/core/services/pdf_export_service.dart` |
| 6 | Conquistas Expandidas (30) | ✅ | `app/lib/shared/database/app_database.dart` + `gamification.dart` |
| 7 | Filtros Avançados no Histórico | ✅ | `app/lib/features/history/presentation/screens/history_screen.dart` + `history_filter_service.dart` |

### Checklist de saída (7/7 com evidência)

| Item | Arquivo(s) | Teste(s) | Fluxo manual esperado |
|------|------------|----------|-----------------------|
| Push | `notification_settings_screen.dart`, `notification_service.dart`, `local_storage.dart` | `test/unit/notification_preferences_storage_test.dart` | Toggle/horário persistem após reabrir app |
| Tutorial | `onboarding_tutorial.dart`, `home_screen.dart` | `test/widget/onboarding_tutorial_test.dart` | Mostra uma vez e pode ser pulado |
| Share | `workout_share_service.dart`, `workout_detail_screen.dart` | `test/unit/workout_share_service_test.dart` | Compartilhar no detalhe com feedback |
| PDF | `pdf_export_service.dart`, `workout_detail_screen.dart` | `test/unit/pdf_export_service_test.dart` | Exportar no detalhe com feedback |
| Filtros | `history_screen.dart`, `history_filter_service.dart` | `test/unit/history_filter_service_test.dart` | Lista muda por grupo/exercício/data |
| Conquistas 30 | `app_database.dart`, `gamification.dart`, `achievements_screen.dart` | Cobertura indireta via seed/carregamento | Catálogo expandido visível sem quebra |
| Integração geral | `main.dart`, `profile_screen.dart`, `providers.dart` | Suite unit/widget adicionada | Home/Histórico/Detalhe/Perfil integrados |

### Observação de validação de ambiente

No ambiente atual, a execução da pipeline Flutter está bloqueada por configuração local de SDK no WSL (toolchain Windows sem binário Linux `dart`):
- `flutter pub get`
- `dart run build_runner build --delete-conflicting-outputs`
- `flutter analyze`
- `flutter test`

---

## ✅ Phase 3: Premium + Cloud — COMPLETA

Entregas desta fase:

- API premium/analytics integrada e protegida por premium guard (402 para bloqueio).
- Webhook RevenueCat com atualização de status de assinatura.
- Estatísticas avançadas no app com gating premium.
- Fluxo premium app-side concluído (assinar/restaurar/status).
- Cloud sync e resolução de conflito consolidados para o escopo da fase.
- Testes de backend atualizados para fluxos premium principais.

---

## ✅ Phase 4: Growth — COMPLETA

Itens planejados:
- Apple Health / Google Fit
- Internacionalização (i18n)
- Features sociais/referral

Entregas concluídas:
- API social/community base: feed, share, like, follow, templates publicados e clone.
- Tela de comunidade no app consumindo feed e templates populares.
- Referral program completo (API + tela de indicação e resgate no app).
- i18n base implementado (PT/EN/ES com seletor persistente no perfil).
- Integração Health/Fit implementada no app (permissão, sync diário e persistência local).

---

## ✅ Phase 5: MicroSaaS — COMPLETA

Entregas concluídas:
- AI Coach no app com sugestões de progressão baseadas em histórico real de treino.
- Detecção de platô no AI Coach (análise local de tendência de 1RM/volume por exercício).
- Endpoint premium de analytics para platô: `GET /api/v1/analytics/plateau-detection`.
- Marketplace profissional MVP:
  - API de listagem/detalhe e perfil profissional (`/api/v1/marketplace/professionals*`).
  - Tela de marketplace no app e dashboard de perfil profissional acessível pelo Perfil.
- Consultorias online MVP:
  - API de contratos e chat (`/api/v1/consultations*`) + geração de link de chamada.
  - Dashboard operacional para profissional (`GET /api/v1/professional/dashboard`).
  - Tela de consultorias no app (lista, criação, chat e ação de chamada).
- White-label para academias MVP:
  - API de branding por academia (`/api/v1/whitelabel/config/*`).
  - Tela White-label Studio no app para gerenciar marca da academia.

---

## ✅ Hardening API (P0–P2) — COMPLETO

Objetivo:
- consolidar segurança operacional e robustez pós-entrega das fases.

Escopo concluído:
- **P0 (crítico)**:
  - login social server-side restrito a Google (provedores sem verificação retornam `501`);
  - correção de retorno em `PATCH /users/me`;
  - autenticação admin por `ADMIN_SECRET` via header Bearer (sem hardcode).
- **P1 (estabilidade)**:
  - response envelope reativado com middleware robusto;
  - rate limiting global reativado;
  - sync de schema controlado por `RUNTIME_SCHEMA_SYNC`;
  - remoção de mutação de schema por request em rotas de exercícios/admin.
- **P2 (médio impacto)**:
  - rate limit específico por domínio (`AUTH_RATE_LIMIT`, `SYNC_RATE_LIMIT`, `ADMIN_RATE_LIMIT`);
  - chave de limite por token/IP;
  - normalização de e-mail em auth (`register/login/forgot`);
  - `refresh` validando existência de usuário;
  - invalidação de reset tokens antigos ao solicitar novo reset;
  - testes adicionais para config/rate limiter e normalização de e-mail.

Validação registrada:
- `python3 -m py_compile` nos módulos alterados;
- `PYTHONPATH=. pytest -q tests/test_core.py -q` (passando no ambiente atual);
- `tests/test_api.py` permanece condicionado ao ambiente/dependências locais.

---

## 📝 Release Notes

| Data | Versão | Notas |
|------|--------|-------|
| 2026-04-07 | v1.0.0 | Phase 1 completa (MVP) |
| 2026-04-07 | v1.1.0 | Phase 2 completa (Retention) |
| 2026-04-07 | v1.2.0 | Phase 3 completa (Premium + Cloud) |
| 2026-04-08 | v1.3.0 | Phase 4 completa (Growth) e início da Phase 5 (AI Coach) |
| 2026-04-08 | v1.4.0 | Phase 5 completa (Marketplace + Consultorias + White-label) |
| 2026-04-08 | v1.4.1 | Hardening API P0–P2 concluído |
| 2026-04-08 | v1.5.0-plan | Plano da nova trilha Dashboard & Compliance documentado |
| 2026-04-09 | v1.5.1-dev | Dashboard base + management/social/privacy implementados; início da preparação de go-live |
| 2026-04-09 | v1.5.2-dev | CSRF em cookie auth + workflow CI Playwright para dashboard |
| 2026-04-10 | v1.6.0 | ✅ Dashboard S7-S11 completo: Exercícios, Templates, Gamificação, Branding, Referrals, Premium, Settings, Métricas, Permissões RBAC (25 módulos, 19 endpoints) |
| 2026-04-10 | v1.6.1-docs | 📚 Normalização dos documentos: status unificado para "implementado em código + go-live pendente" |
| 2026-04-11 | v1.7.0-plan | 📋 Branding Architecture + White-Label App + Dashboard Restructure plans criados |
| 2026-04-12 | v1.7.1-dev | ✅ Branding & White-Label implementado: API (migration + 7 endpoints + storage extended), Dashboard (5-tab BrandingModule + gamification expandida + engagement overview), App (TenantConfig + conditional academy selector + branding extended). Zero erros de compilação (Python, Dart, TypeScript) |
| 2026-04-21 | v1.8.0 | 🗂️ Monorepo Migration: 3 repositórios independentes unificados em monorepo. CI/CD (3 workflows), GitFlow, CODEOWNERS, WORKFLOW.md, CONTRIBUTING.md, docker-compose raiz com MinIO |
| 2026-04-21 | v1.8.1-dev | 🔧 Migrations adicionais: `description` em exercises, `is_superuser` em users. Novos scripts: `grant_superadmin.py`, `convert_legacy_to_global.py` |

---

## ✅ Branding, White-Label & Gamificação (v1.7) — IMPLEMENTADO

Status: **Código completo**. Python, Dart e TypeScript compilam sem erros.

### Entregas — API (FastAPI)

| # | Arquivo | Descrição |
|---|---|---|
| 1 | `alembic/versions/010_add_branding_assets.py` | Migration: 11 colunas (`dashboard_logo_url`, `app_icon_1024_url`, `brand_version`, etc.) |
| 2 | `app/models/whitelabel.py` | Model estendido com assets de dashboard + app + versioning |
| 3 | `app/routers/branding.py` | **NOVO** — 7 endpoints: GET/PATCH `/management/branding`, POST dashboard-logo, app-logo, app-icons, favicon, DELETE reset-assets, GET `/branding/public/{slug}` |
| 4 | `app/services/storage.py` | Extended: `upload_to()`, `upload_and_resize()` (Pillow), `update_manifest()`, `delete_prefix()` |
| 5 | `app/routers/users.py` | Avatar stub → MinIO upload real + DB update |
| 6 | `app/core/config.py` | `MINIO_*` vars adicionadas ao Settings pydantic |
| 7 | `api/.env` | Vars MinIO configuradas |
| 8 | `api/.env.example` | Template com vars MinIO |
| 9 | `docker-compose.production.yml` | Serviço MinIO adicionado ao compose production |
| 10 | `app/routers/management.py` | Endpoints whitelabel marcados DEPRECATED (compatibilidade mantida) |

### Entregas — Dashboard (React + TypeScript)

| # | Arquivo | Descrição |
|---|---|---|
| 11 | `src/shared/theme/branding.ts` | `BrandingPayload` + `BrandingTheme` estendidos com 15+ novos campos |
| 12 | `src/shared/hooks/useBrandingTheme.ts` | Cache v2, favicon dinâmico, endpoint `/management/branding`, `branding-updated` event |
| 13 | `src/modules/branding/BrandingModule.tsx` | **Reescrito** — 5 tabs: Identidade Visual, Logo Dashboard, Ícones App, Preview, Avançado |
| 14 | `src/modules/gamification/GamificationModule.tsx` | **Expandido** — 3 tabs: Conquistas (com chart), Regras XP, **Desafios** (CRUD completo) |
| 15 | `src/modules/overview/OverviewModule.tsx` | **Expandido** — Engagement stats (streak, conversão premium) + Alertas widget |

### Entregas — App Flutter

| # | Arquivo | Descrição |
|---|---|---|
| 16 | `lib/core/config/tenant_mode.dart` | **NOVO** — `TenantMode` enum (central/whitelabel) |
| 17 | `lib/core/config/tenant_features.dart` | **NOVO** — Feature flags por modo (selector, ranking, challenges) |
| 18 | `lib/core/config/tenant_config.dart` | **NOVO** — Singleton: dart-define → bundle JSON → API → central fallback |
| 19 | `lib/core/branding/runtime_branding.dart` | Estendido: dashboard/app icons, adaptive icons, `brand_version` |
| 20 | `lib/main.dart` | Boot sequence: `TenantConfig.resolve()` antes do runApp |
| 21 | `lib/shared/di/providers.dart` | `tenantConfigProvider` adicionado |
| 22 | `features/onboarding/.../onboarding_screen.dart` | Academy selector condicional (só aparece em central mode) |
| 23 | `assets/config/tenant_config.json` | **NOVO** — Template de configuração white-label |
| 24 | `assets/logos/` | **NOVO** — Diretório para logos por academia |
| 25 | `pubspec.yaml` | Asset paths: `assets/config/`, `assets/logos/` |

### Verificação

| Check | Resultado |
|---|---|
| `python3 -m py_compile` (API) | ✅ Zero erros |
| `flutter analyze` (App) | ✅ Zero erros |
| `npx tsc --noEmit` (Dashboard) | ✅ Zero erros |

### Pendências para Go-Live

- [x] Instalar Pillow (`pillow>=10.0.0` adicionado a `api/pyproject.toml`, instalado em venv) — concluído 2026-06-30
- [x] Rodar `alembic upgrade head` — validado em dev local 2026-06-30, com fix prévio em `api/app/core/database.py` (import ausente de `app.models` quebrava bootstrap paralelo; cadeia Alembic em si sempre funcionou). Ver RISK-011 (resolvido) em [`.claude/context/risks.md`](.claude/context/risks.md). **Pendente:** rodar contra o banco de staging/produção real quando esses ambientes existirem.
- [ ] Validar uploads end-to-end com MinIO ativo
- [ ] Dashboard E2E staging com API real
- [ ] Testar build per-academia (`--dart-define=ACADEMY_SLUG=...`)

---

## 🔗 Links úteis

- [README.md](README.md)
- [app/README.md](app/README.md)
- [api/README.md](api/README.md)
- [GAP_ANALYSIS.md](GAP_ANALYSIS.md)
- [DASHBOARD_PLAN.md](DASHBOARD_PLAN.md)
- [DASHBOARD_RESTRUCTURE_PLAN.md](DASHBOARD_RESTRUCTURE_PLAN.md)
- [BRANDING_ARCHITECTURE.md](BRANDING_ARCHITECTURE.md)
- [APP_WHITE_LABEL_PLAN.md](APP_WHITE_LABEL_PLAN.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)
