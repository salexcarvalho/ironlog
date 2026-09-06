# 📋 PRODUCT REQUIREMENTS DOCUMENT (PRD) — IRONLOG

> **Version:** 2.1 (Phase 1-5 + Hardening P0-P2 + Dashboard S1-S11)
> **Date:** 2026-04-10
> **Status:** ✅ Fases 1-5 completas | ✅ Hardening API P0-P2 | ✅ Dashboard & Compliance implementado em código | 🚧 Go-live (staging/deploy/piloto)
> **Author:** IronLog Product Team

[📊 Ver STATUS.md para progresso completo](STATUS.md)

---

## 1. EXECUTIVE SUMMARY

### 1.1 Product Name

**IronLog** — *Registre. Evolua. Supere-se.*

### 1.2 Product Vision

Ser a plataforma fitness mais prática para usuários, profissionais e academias, com experiência mobile rápida para treino e operação de gestão via dashboard web multi-tenant.

### 1.3 Problem Statement

| Problem | Impact |
|---------|--------|
| Apps existentes são complexos e lentos | Usuários abandonam após 1 semana |
| Muitos formulários e etapas | Fricção no momento do treino |
| Falta de motivação visual | Sem retenção a longo prazo |
| Não funciona offline | Inútil na academia sem sinal |
| Sem senso de progresso | Usuário não vê evolução |

### 1.4 Solution

Um app **offline-first** que permite registrar um exercício em **2 toques**, com gamificação visual (streaks, níveis, conquistas) que motiva retorno diário.

### 1.5 Target Audience

| Segment | Description | Size (Brazil) |
|---------|-------------|---------------|
| **Iniciantes** | 0-6 meses de academia | ~8M |
| **Intermediários** | 6 meses - 3 anos | ~12M |
| **Avançados** | 3+ anos, buscam métricas | ~5M |
| **Total TAM** | Praticantes de treino em academia (força, cardio, HIIT) | ~25M+ |

### 1.6 Management Personas (Dashboard)

| Persona | Primary Goals | Main Pain |
|---------|---------------|-----------|
| **Gym Owner** | Receita, retenção, ocupação, compliance | Falta visão operacional consolidada |
| **Gym Manager** | Execução diária, no-show, agenda, qualidade | Operação manual dispersa em planilhas |
| **Professional** | Gerir alunos em múltiplas academias | Contexto fragmentado e pouco previsível |

### 1.7 Business Model

**Freemium** — gratuito com anúncios, Premium a R$ 9,90/mês.

Trilha B2B ativa: Dashboard Web de gestão (academia/profissional) com monetização modular (assinatura por tenant + add-ons).

---

## 2. GOALS & METRICS

### 2.1 North Star Metric

**Weekly Active Workout Loggers** — número de usuários que registram ≥1 treino por semana.

### 2.2 Key Metrics (Mobile Product)

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Day 1 Retention** | > 60% | Users who open app on Day 2 |
| **Day 7 Retention** | > 35% | Users active on Day 7 |
| **Day 30 Retention** | > 20% | Users active on Day 30 |
| **Time to First Workout** | < 2 min | From app open to first log |
| **Workout Completion Rate** | > 85% | Started vs. finished |
| **App Store Rating** | > 4.5 stars | Play Store & App Store |
| **Crash-free Sessions** | > 99.5% | Firebase Crashlytics |

### 2.3 Business Metrics (12-month targets)

| Metric | Target |
|--------|--------|
| **Downloads (Month 6)** | 50,000 |
| **Monthly Active Users** | 20,000 |
| **Premium Conversion** | > 4% |
| **MRR (Month 6)** | R$ 5,000 |
| **Ad Revenue per MAU** | R$ 0.80/mês |

### 2.4 Dashboard Goals

| Goal | Objective |
|------|-----------|
| **Gestão operacional** | Reduzir no-show, melhorar utilização e resposta operacional |
| **Retenção da academia** | Aumentar recorrência por acompanhamento e ranking opt-in |
| **Produtividade profissional** | Permitir gestão multi-academia no mesmo portal |
| **Compliance forte** | Operacionalizar LGPD com trilha de auditoria e SLA |

### 2.5 Dashboard KPIs (V1)

| KPI | Meta inicial |
|-----|--------------|
| **Dashboard WAU (gestores/profissionais)** | >= 60% dos usuários elegíveis por tenant |
| **No-show em consultas** | Redução >= 20% vs baseline do piloto |
| **Tempo de resposta em consultas** | P50 <= 2h e P95 <= 24h |
| **Opt-in no ranking por academia** | >= 35% da base ativa por tenant |
| **SLA LGPD (requisições de titular)** | 100% dentro do prazo interno definido |

---

## 3. SCOPE

### 3.1 Delivered Scope (Phase 1-5 + Hardening)

| Stream | Status | Notes |
|--------|--------|-------|
| Mobile Core + Offline-first + Gamification | ✅ Entregue | Phases 1-2 |
| Premium + Cloud Sync + Advanced Analytics | ✅ Entregue | Phase 3 |
| Growth (Health/Fit, i18n, social/referral base) | ✅ Entregue | Phase 4 |
| MicroSaaS (Marketplace, Consultorias, AI Coach, White-label) | ✅ Entregue | Phase 5 |
| API Hardening (P0-P2) | ✅ Entregue | Segurança e robustez operacional |

### 3.2 Active Scope (Dashboard & Compliance)

| Feature | Priority | Description |
|---------|----------|-------------|
| **Dashboard Web separado (`dashboard/`)** | P0 | Portal React para gestão de academia e profissional |
| **RBAC granular + contexto de tenant (`gym_id`)** | P0 | Controle por papel e permissões por academia |
| **Gestão multi-academia para profissional** | P0 | Um usuário profissional com múltiplos vínculos |
| **Ranking social opt-in por academia** | P1 | Leaderboard por período e tenant, não global |
| **Central LGPD operacional** | P0 | Consentimento, direitos do titular, auditoria e retenção |
| **Moderação social** | P1 | Reports, revisão e ações administrativas auditáveis |

### 3.3 Out of Scope (Current Cycle)

| Feature | Reason |
|---------|--------|
| Ranking global cross-tenant | Risco alto de privacidade e baixa relevância local |
| Marketplace público web para consumidores | Foco do dashboard é operação B2B/B2B2C |
| BI avançado com data warehouse dedicado | Programado para pós-V1 |
| Compliance enterprise avançado (ex.: residência multi-país) | Planejado após validação de produto |

---

## 4. FUNCTIONAL REQUIREMENTS

### 4.1 User Profile

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-001 | User can set their name | Name persists across sessions |
| FR-002 | User can set weekly goal (3-7 workouts) | Goal displayed on home screen |
| FR-003 | User can toggle unit system (kg/lbs) | All weights update accordingly |
| FR-004 | User can view their stats | Total workouts, streak, level, XP visible |
| FR-005 | User can edit avatar | Avatar saved locally |

### 4.2 Exercise Library

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-010 | App ships with 80 pre-loaded exercises | Covers all major muscle groups |
| FR-011 | Exercises are categorized by muscle group | Color-coded categories |
| FR-012 | Users can search exercises | Search by name returns matches |
| FR-013 | Users can create custom exercises | Custom exercises saved locally |
| FR-014 | Custom exercises are distinguishable | Marked as "custom" in UI |

### 4.3 Workout Templates

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-020 | User can create a workout template | Name + list of exercises |
| FR-020a | Template has default values per exercise | Default weight, reps, sets |
| FR-021 | User can edit a template | Modify exercises and defaults |
| FR-022 | User can delete a template | Confirmation dialog required |
| FR-023 | User can reorder exercises in template | Drag-and-drop |
| FR-024 | User can have up to 4 templates (free tier) | Premium = unlimited |

### 4.4 Active Workout Logging

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-030 | User can start a workout from template | Pre-populated with defaults |
| FR-031 | App shows a workout timer | Visible at all times during workout |
| FR-032 | User can log each exercise | Input weight, reps, sets |
| FR-033 | User can add notes to an exercise | Free text, optional |
| FR-034 | User can skip an exercise | Marked as skipped, not deleted |
| FR-035 | User can finish a workout | Calculates total volume |
| FR-036 | User can pause a workout | Timer pauses |
| FR-037 | User can cancel a workout | Confirmation dialog, data discarded |
| FR-038 | UI shows progress (completed / total exercises) | Visual progress bar |
| FR-039 | Completed exercises show checkmark | Visual feedback per exercise |

### 4.5 Workout History

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-040 | User can view history by week/month/all | Tab-based navigation |
| FR-041 | Each history entry shows summary | Name, duration, exercises count, volume |
| FR-042 | User can tap to see workout details | Full exercise breakdown |
| FR-043 | User can filter by muscle group | Filter applies to list |
| FR-044 | Free users see last 30 days | Premium = unlimited history |

### 4.6 Evolution Chart

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-050 | User can select an exercise to track | Dropdown selector |
| FR-051 | Chart shows weight progression over time | Line chart with data points |
| FR-052 | User can select time period | 30d, 90d, 1y, all |
| FR-053 | Summary shows initial vs. current weight | Percentage change displayed |
| FR-054 | Free users can track 1 exercise | Premium = unlimited |

### 4.7 Gamification

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-060 | Streak increments on consecutive days | Resets if day missed |
| FR-061 | Longest streak is tracked | Personal record |
| FR-062 | XP is awarded for completing workouts | 50 XP base + bonuses |
| FR-063 | User levels up based on XP | Level title displayed |
| FR-064 | Achievements unlock automatically | Based on defined conditions |
| FR-065 | User receives notification on achievement | Toast/banner in-app |
| FR-066 | Achievement screen shows locked/unlocked | 10 initial achievements |

### 4.8 Monetization (Ads)

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-070 | Banner ad displayed on home screen | AdMob banner, bottom of screen |
| FR-071 | Interstitial ad shown after finishing workout | 1 ad every 2 workouts |
| FR-072 | Ads are removed for Premium users | Verified via RevenueCat |
| FR-073 | Ad loading failures don't crash the app | Graceful degradation |

### 4.9 Disclaimer

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-080 | Disclaimer shown during onboarding | Must accept to proceed |
| FR-081 | Disclaimer visible in profile screen | Always visible section |
| FR-082 | Disclaimer text matches required wording | Exact text verified in QA |

**Texto exigido (FR-082).** O critério pedia "exact text" e o texto não estava
escrito em lugar nenhum — não havia contra o que verificar. Ele é este, e vive
em `app/lib/core/branding/iron_branding.dart` (`disclaimerLongFor`), com o nome
do app interpolado para white-label:

> O {app} é um aplicativo de registro de treinos e NÃO substitui orientação
> profissional. Consulte sempre um profissional de educação física antes de
> iniciar qualquer programa de exercícios. Respeite seus limites e não execute
> movimentos que causem dor. Seus treinos ficam salvos no aparelho e, no plano
> Premium, também são enviados para a sua conta na nuvem.

A última frase dizia "os dados são armazenados localmente no seu dispositivo"
até 06/09/2026. Deixou de ser verdade quando o backup em nuvem passou a rodar
ao fim de cada treino (`CloudBackupService.enviarPendentes`), e nome e e-mail
já iam para o servidor no cadastro. A versão curta usada no perfil
(`disclaimerShortFor`) não fala de armazenamento e continua igual.

### 4.10 Dashboard, Social & LGPD

| ID | Requirement | Acceptance Criteria |
|----|-------------|--------------------|
| FR-090 | Portal web de gestão separado do app mobile | Aplicação React em `dashboard/` com login próprio |
| FR-091 | RBAC com `gym_id` obrigatório em operações de gestão | Requisições sem tenant/permissão retornam erro de autorização |
| FR-092 | Profissional pode operar em múltiplas academias | Troca de contexto de academia sem novo login |
| FR-093 | Ranking social por academia é opt-in | Usuário só aparece no ranking após consentimento explícito |
| FR-094 | Ranking por período semanal/mensal | Consulta e visualização por período e tenant |
| FR-095 | Central LGPD suporta acesso, correção, exclusão, portabilidade e anonimização | Fluxos operacionais disponíveis e auditáveis |
| FR-096 | Todas as ações críticas de gestão/compliance são auditadas | Audit log com ator, tenant, ação, timestamp e payload mínimo |
| FR-097 | Política de retenção executa exclusão/anônimização programada | Job agendado com rastreabilidade e resultado por lote |

---

## 5. NON-FUNCTIONAL REQUIREMENTS

### 5.1 Performance

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-001 | App launch time (cold start) | < 2 seconds |
| NFR-002 | Home screen render time | < 500ms |
| NFR-003 | Workout screen load time | < 200ms |
| NFR-004 | Database query (history list) | < 100ms |
| NFR-005 | Chart render time | < 500ms |
| NFR-006 | APK size | < 25 MB |
| NFR-007 | Memory usage (steady state) | < 150 MB |

### 5.2 Reliability

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-010 | Crash-free sessions | > 99.5% |
| NFR-011 | Data loss prevention | Zero workout data loss |
| NFR-012 | Offline functionality | 100% core features work offline |

### 5.3 Compatibility

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-020 | Android minimum | Android 7.0 (API 24) |
| NFR-021 | iOS minimum | iOS 13.0 |
| NFR-022 | Screen sizes | Phones (4.7" - 6.9") |
| NFR-023 | Tablet support | Basic support (no optimization in MVP) |

### 5.4 Accessibility

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-030 | Minimum tap target size | 44×44px |
| NFR-031 | Minimum text size | 14px |
| NFR-032 | Color contrast ratio | > 4.5:1 (WCAG AA) |
| NFR-033 | Screen reader support | Basic VoiceOver / TalkBack |

### 5.5 Security & Privacy

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-040 | No PII sent to third parties | Only device ID for analytics |
| NFR-041 | Local database | No encryption required (MVP) |
| NFR-042 | Privacy policy | Available in app and store listing |

---

## 6. USER STORIES

### 6.1 Onboarding

```
As a new user,
I want to set up my profile in under 30 seconds,
So I can start logging workouts immediately.

Acceptance Criteria:
- Enter name (required)
- Select weekly goal (3-7, default 4)
- Select unit system (kg/lbs, default kg)
- Accept disclaimer
- Land on home screen
```

### 6.2 First Workout

```
As a new user,
I want to create my first workout template and log exercises,
So I can track what I did at the gym.

Acceptance Criteria:
- Tap "Create New Workout"
- Name it (e.g., "Peito & Tríceps")
- Add exercises from library
- Set default weight, reps, sets
- Save
- Tap "Start Workout"
- Log each exercise as I complete it
- Finish and see summary
```

### 6.3 Quick Log

```
As a returning user,
I want to start my regular workout in 1 tap,
So I don't waste time at the gym.

Acceptance Criteria:
- Open app
- See my last workout template
- Tap "Start" → goes directly to exercise log
```

### 6.4 Track Progress

```
As an intermediate user,
I want to see my strength progression over time,
So I know if I'm getting stronger.

Acceptance Criteria:
- Go to Evolution tab
- Select exercise (e.g., Supina Reta)
- See line chart of weight over time
- See initial vs. current weight + % change
- See personal record
```

### 6.5 Maintain Streak

```
As a motivated user,
I want to see my current streak and not break it,
So I stay consistent with my training.

Acceptance Criteria:
- Streak visible on home screen
- Streak increments after each day with a workout
- Streak resets to 0 if a day is missed
- Notification warning at risk of breaking streak
```

### 6.6 Unlock Achievements

```
As a gamification-loving user,
I want to earn achievements through my workout habits,
So I feel a sense of accomplishment.

Acceptance Criteria:
- Achievements unlock automatically
- Notification shown when achievement earned
- Achievement screen shows progress toward locked ones
- 10 achievements available in MVP
```

---

## 7. USER FLOWS

### 7.1 First-Time User Flow

```
Open App
  │
  ▼
Onboarding Screen 1: Welcome + App name
  │
  ▼
Onboarding Screen 2: Features overview (3 slides)
  │
  ▼
Profile Setup: Name + Goal + Units
  │
  ▼
Disclaimer: Accept / Decline (must accept)
  │
  ▼
Home Screen (empty state)
  │
  ├─► CTA: "Create Your First Workout"
  │     │
  │     ▼
  │   Exercise Library → Select exercises → Save as template
  │     │
  │     ▼
  │   "Start Workout" → Active Workout Screen
  │     │
  │     ▼
  │   Log exercises → Finish → Summary
  │     │
  │     ▼
  │   Achievement: "First Step" unlocked 🎉
  │     │
  │     ▼
  │   Home Screen (with first workout data)
  │
  └─► CTA: "Browse Exercise Library"
        │
        ▼
      Exercise Library (browse-only mode)
```

### 7.2 Returning User Flow (Daily)

```
Open App (< 2s)
  │
  ▼
Home Screen
  ├─ Streak: 🔥 7 days
  ├─ Level: 12 — Guerreiro de Ferro
  └─ CTA: "Iniciar Treino"
  │
  ▼
Tap "Iniciar Treino" (1 tap)
  │
  ▼
Active Workout Screen
  ├─ Timer starts automatically
  ├─ Exercise 1: [50kg] [12 reps] [4 sets] → ✓
  ├─ Exercise 2: [20kg] [10 reps] [3 sets] → ✓
  ├─ Exercise 3: [35kg] [12 reps] [3 sets] → ✓
  └─ ... continue until all exercises done
  │
  ▼
Tap "Finalizar Treino"
  │
  ▼
Summary Screen
  ├─ Duration: 42 min
  ├─ Exercises: 6/6
  ├─ Total Volume: 2,840 kg
  └─ XP Earned: +50 XP
  │
  ▼
Home Screen (updated)
  ├─ Streak: 🔥 8 days (+1)
  ├─ XP: 4,250 → 4,300
  └─ Interstitial ad (every 2nd workout)
```

### 7.3 Achievement Unlock Flow

```
User finishes workout
  │
  ▼
FinishWorkoutSession Use Case
  ├─ Saves workout to database
  ├─ Updates streak
  ├─ Awards XP
  └─ Triggers CheckAchievements
        │
        ▼
     Evaluate all achievement conditions
        │
        ├─ New achievement unlocked?
        │     │
        │     ▼
        │   Show achievement toast
        │     │
        │     ▼
        │   Increment achievement count
        │     │
        │     ▼
        │   Save to user_achievements table
        │
        └─ No new achievements
              │
              ▼
            (no action)
```

---

## 8. PREMIUM FEATURES

### 8.1 Feature Comparison

| Feature | Free | Premium |
|---------|------|---------|
| Workout templates | 4 | Unlimited |
| History | 30 days | Unlimited |
| Evolution charts | 1 exercise | Unlimited |
| Ad-free | ❌ Banner + Interstitial | ✅ |
| Cloud backup | ❌ | ✅ |
| Advanced stats | ❌ | ✅ |
| Export data (CSV/PDF) | 1x/month | Unlimited |
| 1RM estimation | ❌ | ✅ |
| Volume heatmap | ❌ | ✅ |
| Weekly volume breakdown | ❌ | ✅ |
| Premium badge | ❌ | ✅ |
| Early access to features | ❌ | ✅ |

### 8.2 Pricing

| Plan | Price | Notes |
|------|-------|-------|
| **Monthly** | R$ 9,90/mês | Default plan |
| **Annual** | R$ 79,90/ano | 33% savings (Phase 3) |
| **Trial** | 7 days free | New users only |

### 8.3 Upsell Triggers

1. Template limit reached (4th template created)
2. History older than 30 days accessed
3. Second evolution chart attempted
4. 7-day streak celebration screen
5. Personal record celebration
6. Profile → Premium tab
7. Export attempted (after free monthly use)

---

## 9. RISK ASSESSMENT

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Low retention after Week 1 | High | Critical | Onboarding tutorial, push notifications, streaks |
| Ad revenue too low | Medium | High | Focus on conversion to Premium |
| Competitor launches similar feature | Medium | Medium | Build brand loyalty, unique gamification |
| App store rejection (disclaimer) | Low | High | Clear disclaimer, follow guidelines |
| Data loss bugs | Low | Critical | Extensive testing, backup strategy |
| Flutter performance on low-end Android | Medium | High | Test on devices from 2019+, optimize renders |

---

## 10. ROADMAP & SUCCESS CRITERIA (2026)

### 10.1 Baseline Completed

| Track | Status |
|-------|--------|
| Phase 1-5 product delivery | ✅ Completed |
| API Hardening P0-P2 | ✅ Completed |

### 10.2 Active Go-live Track — Dashboard & Compliance

| Sprint | Focus | Outcome | Status |
|--------|-------|---------|--------|
| Sprint 1 | Fundação RBAC + multi-tenant | Controle de acesso por `role` + `gym_id` | ✅ Implementado |
| Sprint 2 | Dashboard gestão V1 | KPIs operacionais e ações de gestão principais | ✅ Implementado |
| Sprint 3 | Ranking social + moderação | Leaderboard opt-in por academia + fila de reports | ✅ Implementado |
| Sprint 4 | LGPD operacional | Direitos do titular + auditoria + retenção | ✅ Implementado |
| Sprint 5 | Agenda + monetização modular | Consultorias com no-show control e cobrança modular | ✅ Implementado |
| Sprint 6 | Piloto + rollout | Staging/E2E/deploy + 3-5 academias ativas | 🚧 Em andamento |

### 10.3 Success Criteria — Dashboard V1

- [x] `dashboard/` implementado e integrado à API em ambiente de desenvolvimento
- [x] RBAC + isolamento por tenant implementados
- [x] Ranking semanal/mensal opt-in por academia implementado
- [x] Central LGPD + audit log operacional implementados
- [ ] `dashboard/` validado em staging e publicado em produção
- [ ] KPI de adoção WAU >= 60% nos tenants piloto
- [ ] KPI de no-show com redução >= 20% no piloto

---

## 11. OUT OF SCOPE (Current Backlog)

| Item | Reason |
|------|--------|
| MFA avançado (WebAuthn/hardware key) | Pós-V1, depende de maturidade de operação |
| BI enterprise com cubos analíticos | Backlog após validação de KPIs do V1 |
| Ranking global entre academias | Mantido fora por privacidade e contexto competitivo |
| Data residency multi-região | Escopo enterprise futuro |

---

## 12. GLOSSARY

| Term | Definition |
|------|-----------|
| **Workout Template** | A saved workout plan with exercises, default weights, reps, sets |
| **Workout Session** | An actual completed workout (instance of a template or freestyle) |
| **Streak** | Consecutive days with at least 1 logged workout |
| **XP** | Experience points earned from workout activities |
| **Level** | User progression tier based on accumulated XP |
| **Achievement** | Milestone badge unlocked by meeting specific conditions |
| **Volume** | Total weight lifted (weight × reps × sets × exercises) |
| **1RM** | One-rep max — estimated maximum weight for 1 repetition |
| **PR** | Personal Record — best performance on an exercise |
| **Gym (Tenant)** | Academia como unidade de isolamento de dados e permissões |
| **Role** | Papel funcional dentro da academia (ex.: owner, manager, professional) |
| **Permission** | Capacidade granular autorizada para um papel |
| **Opt-in** | Consentimento explícito para participar de ranking/compartilhamento |
| **LGPD Request** | Solicitação de direito do titular (acesso, correção, exclusão, etc.) |

---

**END OF PRD**
