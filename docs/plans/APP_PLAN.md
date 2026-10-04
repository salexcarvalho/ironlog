# 📱 IRONLOG — APP PLAN

> **Status:** ✅ PHASE 5 COMPLETA (2026-04-10) | ✅ WHITE-LABEL IMPLEMENTED (2026-04-12) | 🚧 Pendente: E2E tests, deploy
> **Arquivos:** 70+ arquivos Flutter/Dart
> **Linhas:** ~16,000+

[📊 Ver STATUS.md para progresso completo](../product/STATUS.md)
[🏢 Ver APP_WHITE_LABEL_PLAN.md para detalhes do white-label](APP_WHITE_LABEL_PLAN.md)

---

## 📋 TABLE OF CONTENTS

1. [Product Overview](#1-product-overview)
2. [Features](#2-features)
3. [UX/UI Design](#3-uxui-design)
4. [Screen Wireframes](#4-screen-wireframes)
5. [Technical Architecture](#5-technical-architecture)
6. [Database Schema (Local)](#6-database-schema-local)
7. [Tech Stack](#7-tech-stack)
8. [Project Structure](#8-project-structure)
9. [State Management](#9-state-management)
10. [Offline-First Strategy](#10-offline-first-strategy)
11. [Gamification System](#11-gamification-system)
12. [Monetization (In-App)](#12-monetization-in-app)
13. [Third-Party Integrations](#13-third-party-integrations)
14. [Security & Privacy](#14-security--privacy)
15. [Testing Strategy](#15-testing-strategy)
16. [CI/CD Pipeline](#16-cicd-pipeline)
17. [Roadmap](#17-roadmap)

---

## 1. PRODUCT OVERVIEW

### 1.1 Purpose

App gratuito para registrar, organizar e acompanhar treinos de academia. **Não** fornece orientação profissional — é apenas uma ferramenta de registro e organização.

### 1.2 Target Audience

| Persona | Descrição |
|---------|-----------|
| **Iniciante** | Começou na academia, quer registrar progresso |
| **Intermediário** | Treina há 6+ meses, quer acompanhar evolução de carga |
| **Avancado** | Experiente, quer métricas detalhadas e histórico longo |

### 1.3 Value Proposition

> "Registre seu treino em **2 toques**. Sem burocracia."

### 1.4 Key Differentiators

- ⚡ Velocidade extrema (1-2 toques por exercício)
- 🔥 Gamificação nativa (streaks, níveis, conquistas)
- 📴 Offline-first (funciona sem internet)
- 🎨 Design dark mode energético

---

## 2. FEATURES

### 2.1 MVP (Fase 1)

| Feature | Prioridade | Descrição |
|---------|-----------|-----------|
| **Cadastro Local** | P0 | Perfil do usuário armazenado localmente |
| **Biblioteca de Exercícios** | P0 | ~80 exercícios pré-cadastrados com grupo muscular |
| **Templates de Treino** | P0 | Criar, editar, excluir treinos personalizados |
| **Registro de Treino Ativo** | P0 | Timer, check-in de exercícios, observações |
| **Histórico Básico** | P0 | Lista de treinos por dia/semana |
| **Gráfico de Evolução** | P1 | Carga × tempo para 1 exercício |
| **Streaks** | P1 | Contador de dias consecutivos |
| **Níveis e XP** | P1 | Sistema de progressão básica |
| **Conquistas** | P1 | 10 conquistas iniciais |
| **Tema Escuro** | P0 | Dark mode padrão |
| **Disclaimer** | P0 | Aviso obrigatório sobre orientação profissional |
| **AdMob (Ads)** | P1 | Banner + intersticial entre treinos |

### 2.2 Fase 2 — Retenção

| Feature | Descrição |
|---------|-----------|
| **Notificações Push** | Lembrete de treino, celebração de streaks |
| **Conquistas Expandidas** | 30 conquistas totais |
| **Gráficos Avançados** | Volume semanal, frequência, PRs |
| **Filtros no Histórico** | Por grupo muscular, período, exercício |
| **Exportar PDF (Free: 1x/mês)** | Compartilhamento de treino |
| **Social Proof** | Compartilhar treino em redes sociais |
| **Onboarding Tutorial** | Tutorial interativo para novos usuários |

### 2.3 Fase 3 — Premium

| Feature | Descrição |
|---------|-----------|
| **Assinatura** | RevenueCat IAP (R$ 9,90/mês) |
| **Zero Anúncios** | Remove todos os ads |
| **Backup em Nuvem** | Sync automático com servidor |
| **Histórico Ilimitado** | Sem restrição de tempo |
| **Estatísticas Avançadas** | Volume semanal, 1RM estimado, heatmaps |
| **Exportação Ilimitada** | CSV/PDF sem limites |
| **Multi-Device Sync** | Mesmo perfil em múltiplos dispositivos |
| **Badges Exclusivos** | Identidade visual Premium |

### 2.4 Fase 4 — Crescimento

| Feature | Descrição |
|---------|-----------|
| **Referral Program** | Indique amigos, ganhe Premium dias |
| **Apple Health / Google Fit** | Integração com dados de saúde |
| **Feed Social** | Comunidade básica dentro do app |
| **Treinos Populares** | Templates mais usados da comunidade |
| **Templates por Objetivo** | Hipertrofia, força, resistência |
| **Internacionalização** | EN, ES, PT |
| **ASO Optimization** | App Store Optimization |

### 2.5 Fase 5 — MicroSaaS

| Feature | Descrição |
|---------|-----------|
| **Marketplace de Profissionais** | Encontrar e contratar educadores físicos |
| **Consultorias Online** | Chat + vídeo com profissional |
| **Treinos Personalizados** | Profissional cria treino para aluno |
| **IA de Progressão** | Sugere carga baseada em histórico |
| **IA de Detecção de Platô** | Alerta quando estagnou |
| **Dashboard do Profissional** | Gerenciar múltiplos alunos |
| **White-Label para Academias** | App customizado para academias |

---

## 3. UX/UI DESIGN

### 3.1 Design Principles

1. **Velocidade > Funcionalidade** — 2 toques para registrar
2. **Dark Mode First** — Tema escuro como padrão
3. **Feedback Visual Imediato** — Animações satisfatórias em cada ação
4. **Progresso Visível** — Streaks, níveis e XP sempre visíveis
5. **Zero Fricção** — Sem formulários longos, sem etapas desnecessárias

### 3.2 Color Palette

```
PRIMARY
├── Orange Accent:    #FF6B35 (CTAs, destaques, energia)
├── Orange Light:     #FF8F5E (hover, states)
└── Orange Dark:      #E55A25 (pressed, active)

DARK THEME
├── Background:       #121212
├── Surface:          #1E1E1E
├── Surface Elevated: #2A2A2A
├── Surface Card:     #252525
└── Border:           #333333

TEXT
├── Primary:          #FFFFFF (90% opacity)
├── Secondary:        #FFFFFF (70% opacity)
├── Tertiary:         #FFFFFF (50% opacity)
└── Disabled:         #FFFFFF (30% opacity)

STATUS
├── Success:          #4CAF50
├── Warning:          #FFC107
├── Error:            #F44336
└── Info:             #2196F3

MUSCLE GROUPS (color-coded)
├── Peito:            #FF6B35 (Orange)
├── Costas:           #2196F3 (Blue)
├── Pernas:           #4CAF50 (Green)
├── Ombros:           #9C27B0 (Purple)
├── Bíceps:           #E91E63 (Pink)
├── Tríceps:          #FF9800 (Amber)
├── Core:             #607D8B (Blue Grey)
└── Full Body:        #FF5252 (Red)
```

### 3.3 Typography

```
Font Family: Inter (Google Fonts)

DISPLAY:    32px / Bold     (Títulos de tela)
H1:         28px / SemiBold (Seções)
H2:         22px / SemiBold (Subseções)
H3:         18px / Medium   (Cards)
BODY:       16px / Regular  (Texto principal)
BODY SMALL: 14px / Regular  (Texto secundário)
CAPTION:    12px / Medium   (Labels, badges)
BUTTON:     16px / SemiBold (CTAs)
```

### 3.4 Spacing System

```
4px base unit:
xs:   4px
sm:   8px
md:   16px
lg:   24px
xl:   32px
xxl:  48px
xxxl: 64px
```

### 3.5 Iconography

- **Library:** Lucide Icons / Material Icons
- **Style:** Outline (2px stroke)
- **Sizes:** 16, 20, 24, 32, 48

---

## 4. SCREEN WIREFRAMES

### 4.1 Navigation Structure

```
Bottom Navigation Bar (5 tabs)
├── 🏠 Home
├── 💪 Treinos
├── ➕ Registrar (FAB central destacado)
├── 📊 Evolução
└── 👤 Perfil
```

### 4.2 Home Screen (Dashboard)

```
┌─────────────────────────────────────────────────┐
│ [Avatar] Olá, João!              [🔔] [⚙️]     │
│ 🔥 7 dias  |  Nível 12 — Guerreiro de Ferro    │
├─────────────────────────────────────────────────┤
│                                                  │
│ ┌──────────────────┐  ┌──────────────────┐     │
│ │ Treinos/semana   │  │ Carga total (kg) │     │
│ │    4 / 4 ✅     │  │     12.450       │     │
│ └──────────────────┘  └──────────────────┘     │
│                                                  │
│ ┌──────────────────────────────────────────────┐│
│ │                                              ││
│ │     ▶  INICIAR TREINO AGORA                 ││
│ │                                              ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│ Último treino                                    │
│ ┌──────────────────────────────────────────────┐│
│ │ 📋 Peito & Tríceps · Ontem · 42min         ││
│ │ 6 exercícios · 2.840kg total               ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│ Conquistas recentes                             │
│ 🏅 7 dias seguidos!  💪 100kg supina!           │
│                                                  │
└─────────────────────────────────────────────────┘
```

### 4.3 Treinos Screen

```
┌─────────────────────────────────────────────────┐
│ Meus Treinos                      [+] [Biblioteca]│
├─────────────────────────────────────────────────┤
│                                                  │
│ ┌─ Drag Handle ────────────────────────────────┐│
│ │ 📋 Treino A — Peito & Tríceps               ││
│ │ 6 exercícios · ~45min                        ││
│ │ ▶ Iniciar                      [✏️] [🗑️]    ││
│ ├──────────────────────────────────────────────┤│
│ │ 📋 Treino B — Costas & Bíceps               ││
│ │ 5 exercícios · ~40min                        ││
│ │ ▶ Iniciar                      [✏️] [🗑️]    ││
│ ├──────────────────────────────────────────────┤│
│ │ 📋 Treino C — Pernas                        ││
│ │ 7 exercícios · ~55min                        ││
│ │ ▶ Iniciar                      [✏️] [🗑️]    ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│ [＋ Criar Novo Treino]                           │
│                                                  │
└─────────────────────────────────────────────────┘
```

### 4.4 Active Workout Screen (Fluxo Rápido)

```
┌─────────────────────────────────────────────────┐
│ ← Voltar    ⏱ 00:12:34    3/6     [⏸ Pausar]  │
├─────────────────────────────────────────────────┤
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━░░░░░░ 50%        │
│                                                  │
│ ┌─ Exercício Atual ────────────────────────────┐│
│ │                                              ││
│ │  🔵 Crucifixo Máquina                       ││
│ │  Peito                                        ││
│ │                                              ││
│ │  Carga: [  35  ] kg                          ││
│ │  Repetições: [  12  ]                        ││
│ │  Séries: [  3  ]                             ││
│ │                                              ││
│ │  [↻ Reforçar]  [✎ Obs]                       ││
│ │                                              ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│ ┌─ Próximos Exercícios ────────────────────────┐│
│ │ ✅ Supina Reta          50kg × 12 × 4      ││
│ │ ✅ Supina Inclinada     20kg × 10 × 3      ││
│ │ 🔵 Crucifixo Máquina    35kg × 12 × 3  ◄──││
│ │ ⬜ Tríceps Corda         25kg × 12 × 3      ││
│ │ ⬜ Tríceps Testa         18kg × 10 × 3      ││
│ │ ⬜ Supino Fechado        40kg × 8 × 3       ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│              [✅ FINALIZAR TREINO]              │
└─────────────────────────────────────────────────┘
```

### 4.5 Histórico Screen

```
┌─────────────────────────────────────────────────┐
│ Histórico                        [📅] [🔍 Filtro]│
│ [Semana] [Mês] [Tudo] ◄── Tabs                 │
├─────────────────────────────────────────────────┤
│                                                  │
│ 📅 Segunda, 06/Abr                              │
│ ┌──────────────────────────────────────────────┐│
│ │ 🔶 Peito & Tríceps · 42min                 ││
│ │ 6 exercícios · 2.840kg · 24 séries         ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│ 📅 Sexta, 04/Abr                                │
│ ┌──────────────────────────────────────────────┐│
│ │ 🟢 Pernas · 55min                          ││
│ │ 7 exercícios · 4.120kg · 28 séries         ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│ 📅 Quarta, 02/Abr                               │
│ ┌──────────────────────────────────────────────┐│
│ │ 🔵 Costas & Bíceps · 38min                 ││
│ │ 5 exercícios · 2.150kg · 20 séries         ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│ 📅 Segunda, 31/Mar                              │
│ ┌──────────────────────────────────────────────┐│
│ │ 🟣 Ombros · 30min                          ││
│ │ 4 exercícios · 1.680kg · 16 séries         ││
│ └──────────────────────────────────────────────┘│
│                                                  │
└─────────────────────────────────────────────────┘
```

### 4.6 Evolução Screen

```
┌─────────────────────────────────────────────────┐
│ Evolução                          [⚙️ Config]   │
├─────────────────────────────────────────────────┤
│                                                  │
│ Exercício: [Supina Reta com Barra ▼]           │
│ Período:   [Últimos 3 meses ▼]                 │
│ Métrica:   [Carga (kg) ▼]                      │
│                                                  │
│ ┌──────────────────────────────────────────────┐│
│ │                                              ││
│ │  📈 LINE CHART                               ││
│ │  ╱╲                                          ││
│ │ ╱  ╲    ╱╲                                   ││
│ │╱    ╲  ╱  ╲     ╱╲                           ││
│ │      ╲╱    ╲   ╱  ╲    ╱                    ││
│ │       ╱      ╲ ╱    ╲  ╱                     ││
│ │      ╱        ╲      ╲╱                      ││
│ │     ╱                  ╲                     ││
│ │    ───────────────────────────────           ││
│ │   Jan    Fev    Mar    Abr                   ││
│ │                                              ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│ 📊 Resumo do Exercício                          │
│ ┌─────────────────┐ ┌─────────────────┐        │
│ │ Carga inicial   │ │ Carga atual     │        │
│ │    40 kg        │ │    55 kg        │        │
│ └─────────────────┘ └─────────────────┘        │
│ ┌─────────────────┐ ┌─────────────────┐        │
│ │ Recorde pessoal │ │ Total sessões   │        │
│ │  58 kg (15/Mar) │ │      24         │        │
│ └─────────────────┘ └─────────────────┘        │
│                                                  │
│ +37.5% de evolução no período                   │
│                                                  │
└─────────────────────────────────────────────────┘
```

### 4.7 Perfil Screen

```
┌─────────────────────────────────────────────────┐
│ Perfil                                          │
├─────────────────────────────────────────────────┤
│                                                  │
│          [Avatar Editable]                       │
│          João Silva                              │
│          Membro desde Jan/2026                   │
│          Nível 12 — Guerreiro de Ferro ⚔️       │
│                                                  │
│ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐           │
│ │  48  │ │  7   │ │ 12.4K│ │  12  │           │
│ │Treinos│ │Streak│ │ kg   │ │Nível │           │
│ └──────┘ └──────┘ └──────┘ └──────┘           │
│                                                  │
│ ⚙️ Configurações                                │
│ ├─ ✏️ Editar perfil                             │
│ ├─ 🎯 Meta semanal: [4 treinos ▼]              │
│ ├─ ⚖️ Unidades: [kg / lbs]                     │
│ ├─ 🔔 Notificações: [Ativadas]                 │
│ ├─ 🎨 Tema: [Escuro / Claro / Sistema]         │
│ ├─ ☁️ Backup & Sincronização                    │
│ └─ ⭐ Assinar Premium                           │
│                                                  │
│ ⚠️ Aviso Importante                             │
│ ┌──────────────────────────────────────────────┐│
│ │ Este aplicativo não substitui orientação     ││
│ │ profissional. Consulte um educador físico    ││
│ │ antes de iniciar qualquer atividade.         ││
│ └──────────────────────────────────────────────┘│
│                                                  │
│ [ℹ️ Sobre] [📜 Privacidade] [📄 Termos] [🚪 Sair]│
│                                                  │
└─────────────────────────────────────────────────┘
```

### 4.8 Conquistas Screen

```
┌─────────────────────────────────────────────────┐
│ Conquistas                        12/50 🏆     │
├─────────────────────────────────────────────────┤
│                                                  │
│ ━━━━━━━━━━━━━━━━━━━━━░░░░░░ 24%                │
│                                                  │
│ ── STREAKS ──                                   │
│ ✅ Primeiro Passo — Completou 1 treino          │
│ ✅ Semana Perfeita — 7 dias seguidos            │
│ 🔒 Maratonista — 30 dias seguidos               │
│ 🔒 Imparável — 90 dias seguidos                 │
│ 🔒 Lenda — 365 dias seguidos                    │
│                                                  │
│ ── VOLUME ──                                    │
│ ✅ Tonelada — 1.000kg em um treino              │
│ ✅ Duas Toneladas — 2.000kg em um treino        │
│ 🔒 Meia Tonelada — 500kg em um treino           │
│ 🔒 Caminhão — 5.000kg em um treino              │
│                                                  │
│ ── RECORDES PESSOAIS ──                        │
│ ✅ Ferro — Supina 100kg                         │
│ 🔒 Titânio — Agachamento 120kg                  │
│ 🔒 Diamante — Terra 150kg                       │
│                                                  │
│ ── FREQUÊNCIA ──                                │
│ ✅ Centenário — 100 treinos completados         │
│ 🔒 Guerreiro — 500 treinos completados          │
│ 🔒 Imortal — 1.000 treinos completados          │
│                                                  │
└─────────────────────────────────────────────────┘
```

### 4.9 Premium Upsell Screen

```
┌─────────────────────────────────────────────────┐
│                                                  │
│              ✨ IRONLOG PREMIUM                  │
│                                                  │
│         Desbloqueie todo o potencial             │
│                                                  │
├─────────────────────────────────────────────────┤
│                                                  │
│  ✅  Sem anúncios — Experiência limpa          │
│  ✅  Estatísticas avançadas                     │
│  ✅  Backup automático na nuvem                 │
│  ✅  Gráficos ilimitados                        │
│  ✅  Exportar dados (CSV/PDF)                   │
│  ✅  Métricas avançadas (1RM, volume semanal)  │
│  ✅  Acesso antecipado a novidades              │
│  ✅  Badge exclusivo no perfil                  │
│                                                  │
│ ┌─────────────────────────────────────────────┐│
│ │                                             ││
│ │            R$ 9,90 / mês                    ││
│ │                                             ││
│ │         🎁 7 dias GRÁTIS                    ││
│ │                                             ││
│ │        [ ASSINAR AGORA ]                    ││
│ │                                             ││
│ │     Cancele quando quiser                   ││
│ │                                             ││
│ └─────────────────────────────────────────────┘│
│                                                  │
│ [Restaurar compras]                             │
│ [Termos de Uso] [Política de Privacidade]       │
│                                                  │
│                              [✕] Fechar (X)    │
└─────────────────────────────────────────────────┘
```

---

## 5. TECHNICAL ARCHITECTURE

### 5.1 Clean Architecture Layers

```
┌──────────────────────────────────────────────────────────────┐
│                     PRESENTATION LAYER                        │
│  Screens → Widgets → ViewModels (Riverpod) → State Notifiers  │
└───────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────┐
│                       DOMAIN LAYER                           │
│  Use Cases → Entities → Repository Interfaces (Abstract)     │
└───────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────┐
│                        DATA LAYER                            │
│  Repository Implementations → Data Sources → Models/DTOs      │
│  ├─ LocalDataSource (Drift/SQLite)                           │
│  ├─ RemoteDataSource (API — future)                          │
│  └─ CacheDataSource (Memory/Riverpod)                        │
└───────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────┐
│                   INFRASTRUCTURE LAYER                       │
│  SQLite DB → HTTP Client → AdMob → RevenueCat → Notifications│
└──────────────────────────────────────────────────────────────┘
```

### 5.2 Data Flow Example — Register Workout

```
User taps "Finalizar Treino"
    │
    ▼
[ActiveWorkoutScreen] calls
    │
    ▼
[FinishWorkoutSession] Use Case
    │
    ├─► Calculates total volume
    ├─► Updates streak (via UpdateStreakUseCase)
    ├─► Checks achievements (via CheckAchievementsUseCase)
    ├─► Awards XP (via CalculateXPUseCase)
    └─► Saves to local DB (via WorkoutRepository)
            │
            ▼
        [WorkoutLocalDataSource] inserts into SQLite
            │
            ▼
        [SyncService] queues for cloud sync (Python FastAPI API)
            │
            ▼
        UI refreshes via Riverpod provider
```

### 5.3 Dependency Injection

- **Riverpod** como container de DI
- Todos os Use Cases, Repositories e Data Sources são providers
- Testabilidade via override de providers

```dart
// Example
final workoutRepositoryProvider = Provider<WorkoutRepository>(
  (ref) => WorkoutRepositoryImpl(
    localDataSource: ref.watch(workoutLocalDataSourceProvider),
    remoteDataSource: ref.watch(workoutRemoteDataSourceProvider),
  ),
);
```

---

## 6. DATABASE SCHEMA (LOCAL)

### 6.1 Engine: Drift (SQLite type-safe)

### 6.2 Tables

```sql
-- USUÁRIO
CREATE TABLE users (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    email         TEXT UNIQUE,
    avatar_url    TEXT,
    weekly_goal   INTEGER DEFAULT 4,
    unit_system   TEXT DEFAULT 'kg',
    is_premium    INTEGER DEFAULT 0,
    created_at    INTEGER NOT NULL,
    updated_at    INTEGER NOT NULL
);

-- GRUPOS MUSCULARES
CREATE TABLE muscle_groups (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    color_hex     TEXT NOT NULL,
    icon_code     TEXT
);

-- EXERCÍCIOS (Biblioteca padrão + customizados)
CREATE TABLE exercises (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    muscle_group_id TEXT REFERENCES muscle_groups(id),
    is_custom       INTEGER DEFAULT 0,
    user_id         TEXT REFERENCES users(id),
    created_at      INTEGER NOT NULL
);

-- TREINOS (Templates)
CREATE TABLE workout_templates (
    id            TEXT PRIMARY KEY,
    user_id       TEXT NOT NULL,
    name          TEXT NOT NULL,
    description   TEXT,
    order_index   INTEGER DEFAULT 0,
    is_active     INTEGER DEFAULT 1,
    created_at    INTEGER NOT NULL,
    updated_at    INTEGER NOT NULL
);

-- EXERCÍCIOS DO TREINO
CREATE TABLE workout_template_exercises (
    id               TEXT PRIMARY KEY,
    template_id      TEXT NOT NULL REFERENCES workout_templates(id),
    exercise_id      TEXT NOT NULL REFERENCES exercises(id),
    order_index      INTEGER DEFAULT 0,
    default_weight   REAL,
    default_reps     INTEGER,
    default_sets     INTEGER
);

-- SESSÕES DE TREINO
CREATE TABLE workout_sessions (
    id               TEXT PRIMARY KEY,
    user_id          TEXT NOT NULL,
    template_id      TEXT REFERENCES workout_templates(id),
    name             TEXT NOT NULL,
    started_at       INTEGER NOT NULL,
    finished_at      INTEGER,
    duration_minutes INTEGER,
    total_volume_kg  REAL DEFAULT 0,
    notes            TEXT,
    is_synced        INTEGER DEFAULT 0
);

-- EXERCÍCIOS REALIZADOS
CREATE TABLE workout_session_exercises (
    id            TEXT PRIMARY KEY,
    session_id    TEXT NOT NULL REFERENCES workout_sessions(id),
    exercise_id   TEXT NOT NULL REFERENCES exercises(id),
    weight_kg     REAL,
    reps          INTEGER,
    sets          INTEGER,
    order_index   INTEGER,
    notes         TEXT,
    is_completed  INTEGER DEFAULT 1
);

-- CONQUISTAS
CREATE TABLE achievements (
    id            TEXT PRIMARY KEY,
    code          TEXT UNIQUE NOT NULL,
    name          TEXT NOT NULL,
    description   TEXT NOT NULL,
    icon_code     TEXT,
    category      TEXT
);

-- CONQUISTAS DESBLOQUEADAS
CREATE TABLE user_achievements (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL,
    achievement_id  TEXT NOT NULL REFERENCES achievements(id),
    unlocked_at     INTEGER NOT NULL
);

-- STREAKS
CREATE TABLE streaks (
    id                TEXT PRIMARY KEY,
    user_id           TEXT UNIQUE NOT NULL,
    current_streak    INTEGER DEFAULT 0,
    longest_streak    INTEGER DEFAULT 0,
    last_workout_date INTEGER,
    updated_at        INTEGER NOT NULL
);

-- GAMIFICAÇÃO
CREATE TABLE user_levels (
    id          TEXT PRIMARY KEY,
    user_id     TEXT UNIQUE NOT NULL,
    level       INTEGER DEFAULT 1,
    xp          INTEGER DEFAULT 0,
    title       TEXT,
    updated_at  INTEGER NOT NULL
);

-- SYNC LOG (para sync futuro com cloud)
CREATE TABLE sync_log (
    id            TEXT PRIMARY KEY,
    entity_type   TEXT NOT NULL,
    entity_id     TEXT NOT NULL,
    action        TEXT NOT NULL,
    payload       TEXT,
    is_synced     INTEGER DEFAULT 0,
    created_at    INTEGER NOT NULL
);
```

### 6.3 Indexes

```sql
CREATE INDEX idx_sessions_user_date ON workout_sessions(user_id, started_at DESC);
CREATE INDEX idx_session_exercises_session ON workout_session_exercises(session_id);
CREATE INDEX idx_template_exercises_template ON workout_template_exercises(template_id);
CREATE INDEX idx_exercises_muscle_group ON exercises(muscle_group_id);
CREATE INDEX idx_user_achievements_user ON user_achievements(user_id);
CREATE INDEX idx_sync_unsynced ON sync_log(is_synced) WHERE is_synced = 0;
```

---

## 7. TECH STACK

### 7.1 Core

| Component | Technology | Version |
|-----------|-----------|---------|
| Framework (App) | Flutter | 3.x |
| Language (App) | Dart | 3.x |
| Runtime (API) | Python | 3.12+ |
| Framework (API) | FastAPI | 0.115+ |
| Min SDK | Android 24 / iOS 13 | — |

### 7.2 State & Architecture (App)

| Component | Technology | Purpose |
|-----------|-----------|---------|
| State Management | Riverpod 2.x | DI + State |
| Navigation | GoRouter | Declarative routing |
| Code Gen | Freezed | Immutability, sealed classes |

### 7.3 Data (App — Local)

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Local DB | Drift (SQLite) | Type-safe SQLite, offline-first |
| Serialization | json_serializable | JSON ↔ Dart |
| Preferences | shared_preferences | Settings simples |

### 7.4 Data (API — Cloud)

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Database | PostgreSQL 16 + pgvector | ACID, JSONB, vector embeddings |
| ORM | SQLAlchemy 2.0 | Type-safe async queries |
| Migrations | Alembic | Schema versioning |
| Cache | Redis 7 | Sessions, rate limiting, features |
| Queue | Celery + Redis | Background jobs, AI tasks |

### 7.5 AI/ML (API)

| Component | Technology | Purpose |
|-----------|-----------|---------|
| ML Models | XGBoost + scikit-learn | Progressão de carga, platô |
| LLM | OpenAI GPT-4o-mini | Insights, chat, geração de treinos |
| Embeddings | text-embedding-3-small + pgvector | Similaridade de usuários |
| CV (future) | MediaPipe | Análise de forma de exercício |

### 7.6 UI (App)

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Charts | fl_chart | Gráficos de evolução |
| Icons | lucide_icons | Icon set consistente |
| Animations | flutter_animate | Micro-interações |
| Responsive | flutter_screenutil | Layout adaptativo |

### 7.7 Monetization & Ads

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Ads | google_mobile_ads | AdMob (banner + intersticial) |
| IAP | purchases_flutter (RevenueCat) | Assinaturas Premium |

### 7.8 Analytics & Monitoring

| Component | Technology | Purpose |
|-----------|-----------|---------|
| App Analytics | Firebase Analytics | Eventos do app |
| Crash (App) | Firebase Crashlytics | Monitoramento de crashes |
| Error (API) | Sentry (Python SDK) | Erros da API |
| Logging (API) | Structlog | Logs estruturados JSON |

### 7.9 Integrations (Future)

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Auth (API) | JWT (python-jose) + bcrypt | Autenticação stateless |
| Push Notifications | firebase_messaging | Push para app |
| Health Data | health (package) | Apple Health / Google Fit |
| Email | Resend | Notificações por email |
| Storage | Cloudflare R2 | Avatares, exports |

### 7.10 Dev Tools

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Code Gen (App) | build_runner | Drift, Freezed, JSON |
| Linting (App) | flutter_lints | Strict lint rules |
| Linting (API) | ruff | Python linting + formatting |
| Testing (App) | mocktail | Mock objects |
| Testing (API) | pytest + pytest-asyncio | Unit + integration tests |
| CI/CD | GitHub Actions | Build, test, deploy |

---

## 8. PROJECT STRUCTURE

```
ironlog/
├── lib/
│   ├── main.dart
│   ├── app.dart
│   │
│   ├── core/                           # Shared core module
│   │   ├── constants/
│   │   │   ├── app_constants.dart      # App-wide constants
│   │   │   ├── exercise_library.dart   # 80 pre-loaded exercises
│   │   │   └── achievement_definitions.dart
│   │   ├── theme/
│   │   │   ├── app_theme.dart
│   │   │   ├── colors.dart
│   │   │   ├── typography.dart
│   │   │   └── spacing.dart
│   │   ├── utils/
│   │   │   ├── date_utils.dart
│   │   │   ├── number_utils.dart
│   │   │   ├── validators.dart
│   │   │   └── formatter_utils.dart
│   │   ├── services/
│   │   │   ├── ad_service.dart
│   │   │   ├── analytics_service.dart
│   │   │   ├── notification_service.dart
│   │   │   ├── sync_service.dart
│   │   │   └── premium_service.dart
│   │   ├── widgets/
│   │   │   ├── ironlog_button.dart
│   │   │   ├── ironlog_card.dart
│   │   │   ├── ironlog_input.dart
│   │   │   ├── streak_display.dart
│   │   │   ├── level_badge.dart
│   │   │   └── empty_state.dart
│   │   ├── errors/
│   │   │   ├── exceptions.dart
│   │   │   └── failures.dart
│   │   └── types/
│   │       └── typedefs.dart
│   │
│   ├── features/
│   │   │
│   │   ├── home/
│   │   │   ├── presentation/
│   │   │   │   ├── screens/
│   │   │   │   │   └── home_screen.dart
│   │   │   │   ├── widgets/
│   │   │   │   │   ├── home_stats_card.dart
│   │   │   │   │   ├── home_recent_workout.dart
│   │   │   │   │   ├── home_achievements_row.dart
│   │   │   │   │   └── home_start_workout_cta.dart
│   │   │   │   └── viewmodels/
│   │   │   │       └── home_viewmodel.dart
│   │   │   └── domain/
│   │   │
│   │   ├── workouts/
│   │   │   ├── data/
│   │   │   │   ├── datasources/
│   │   │   │   │   ├── workout_local_datasource.dart
│   │   │   │   │   ├── exercise_local_datasource.dart
│   │   │   │   │   └── template_local_datasource.dart
│   │   │   │   ├── models/
│   │   │   │   │   ├── workout_template_model.dart
│   │   │   │   │   ├── workout_session_model.dart
│   │   │   │   │   ├── exercise_model.dart
│   │   │   │   │   └── muscle_group_model.dart
│   │   │   │   └── repositories/
│   │   │   │       ├── workout_repository_impl.dart
│   │   │   │       └── exercise_repository_impl.dart
│   │   │   ├── domain/
│   │   │   │   ├── entities/
│   │   │   │   │   ├── workout_template.dart
│   │   │   │   │   ├── workout_session.dart
│   │   │   │   │   ├── exercise.dart
│   │   │   │   │   └── muscle_group.dart
│   │   │   │   ├── repositories/
│   │   │   │   │   ├── workout_repository.dart
│   │   │   │   │   └── exercise_repository.dart
│   │   │   │   └── usecases/
│   │   │   │       ├── create_workout_template.dart
│   │   │   │       ├── update_workout_template.dart
│   │   │   │       ├── delete_workout_template.dart
│   │   │   │       ├── get_workout_templates.dart
│   │   │   │       ├── start_workout_session.dart
│   │   │   │       ├── finish_workout_session.dart
│   │   │   │       ├── get_workout_history.dart
│   │   │   │       └── get_exercises_by_group.dart
│   │   │   └── presentation/
│   │   │       ├── screens/
│   │   │       │   ├── workout_templates_screen.dart
│   │   │       │   ├── active_workout_screen.dart
│   │   │       │   ├── exercise_library_screen.dart
│   │   │       │   └── create_workout_screen.dart
│   │   │       ├── widgets/
│   │   │       │   ├── exercise_card.dart
│   │   │       │   ├── workout_timer.dart
│   │   │       │   ├── exercise_check_in.dart
│   │   │       │   ├── template_list_tile.dart
│   │   │       │   └── exercise_picker.dart
│   │   │       └── viewmodels/
│   │   │           ├── workout_templates_viewmodel.dart
│   │   │           ├── active_workout_viewmodel.dart
│   │   │           └── exercise_library_viewmodel.dart
│   │   │
│   │   ├── history/
│   │   │   ├── presentation/
│   │   │   │   ├── screens/
│   │   │   │   │   └── history_screen.dart
│   │   │   │   ├── widgets/
│   │   │   │   │   ├── history_day_card.dart
│   │   │   │   │   ├── history_list.dart
│   │   │   │   │   └── history_filters.dart
│   │   │   │   └── viewmodels/
│   │   │   │       └── history_viewmodel.dart
│   │   │   └── domain/
│   │   │       └── usecases/
│   │   │           └── get_history_by_period.dart
│   │   │
│   │   ├── evolution/
│   │   │   ├── presentation/
│   │   │   │   ├── screens/
│   │   │   │   │   └── evolution_screen.dart
│   │   │   │   ├── widgets/
│   │   │   │   │   ├── evolution_chart.dart
│   │   │   │   │   ├── evolution_summary.dart
│   │   │   │   │   └── evolution_exercise_picker.dart
│   │   │   │   └── viewmodels/
│   │   │   │       └── evolution_viewmodel.dart
│   │   │   └── domain/
│   │   │       └── usecases/
│   │   │           ├── get_exercise_progress.dart
│   │   │           └── calculate_one_rm.dart
│   │   │
│   │   ├── gamification/
│   │   │   ├── data/
│   │   │   │   ├── datasources/
│   │   │   │   └── repositories/
│   │   │   ├── domain/
│   │   │   │   ├── entities/
│   │   │   │   │   ├── achievement.dart
│   │   │   │   │   ├── streak.dart
│   │   │   │   │   └── user_level.dart
│   │   │   │   ├── repositories/
│   │   │   │   └── usecases/
│   │   │   │       ├── check_achievements.dart
│   │   │   │       ├── update_streak.dart
│   │   │   │       ├── calculate_xp.dart
│   │   │   │       └── get_level_title.dart
│   │   │   └── presentation/
│   │   │       ├── screens/
│   │   │       │   └── achievements_screen.dart
│   │   │       └── widgets/
│   │   │           ├── achievement_badge.dart
│   │   │           └── streak_indicator.dart
│   │   │
│   │   ├── profile/
│   │   │   ├── presentation/
│   │   │   │   ├── screens/
│   │   │   │   │   └── profile_screen.dart
│   │   │   │   └── viewmodels/
│   │   │   │       └── profile_viewmodel.dart
│   │   │   └── domain/
│   │   │
│   │   └── premium/
│   │       ├── data/
│   │       ├── domain/
│   │       │   └── usecases/
│   │       │       ├── check_premium_status.dart
│   │       │       └── launch_purchase.dart
│   │       └── presentation/
│   │           ├── screens/
│   │           │   └── premium_screen.dart
│   │           └── widgets/
│   │               ├── premium_feature_list.dart
│   │               └── premium_paywall.dart
│   │
│   └── shared/
│       ├── database/
│       │   ├── app_database.dart
│       │   ├── daos/
│       │   │   ├── user_dao.dart
│       │   │   ├── exercise_dao.dart
│       │   │   ├── workout_template_dao.dart
│       │   │   ├── workout_session_dao.dart
│       │   │   └── achievement_dao.dart
│       │   └── migrations/
│       │       └── v1_initial.dart
│       ├── router/
│       │   └── app_router.dart
│       └── di/
│           └── providers.dart
│
├── assets/
│   ├── icons/
│   ├── images/
│   ├── fonts/
│   │   └── Inter/
│   └── translations/
│       └── pt-BR.json
│
├── test/
│   ├── unit/
│   │   ├── domain/
│   │   │   └── usecases/
│   │   └── data/
│   │       └── repositories/
│   ├── widget/
│   │   └── screens/
│   └── integration/
│       └── workout_flow_test.dart
│
├── integration_test/
│   └── app_test.dart
│
├── pubspec.yaml
├── analysis_options.yaml
├── build.yaml
├── flutter_launcher_icons.yaml
├── devtools_options.yaml
└── README.md
```

---

## 9. STATE MANAGEMENT

### 9.1 Riverpod Architecture

```
Provider Types Used:
├── Provider<T>          — Immutável (Use Cases, Repositories)
├── StateProvider<T>     — State simples (filtros, sorting)
├── StateNotifierProvider — State complexo com lógica
├── FutureProvider<T>    — Async data loading
├── StreamProvider<T>    — Real-time data (future sync)
└── ChangeNotifierProvider — Legacy (if needed)
```

### 9.2 Key Providers

```dart
// Root providers
final databaseProvider = Provider<AppDatabase>((ref) => AppDatabase());
final adServiceProvider = Provider<AdService>((ref) => AdService());
final analyticsServiceProvider = Provider<AnalyticsService>((ref) => AnalyticsService());

// Feature providers
final workoutRepositoryProvider = Provider<WorkoutRepository>(...);
final exerciseRepositoryProvider = Provider<ExerciseRepository>(...);
final gamificationRepositoryProvider = Provider<GamificationRepository>(...);

// ViewModels
final homeViewModelProvider = StateNotifierProvider<HomeViewModel, HomeState>(...);
final activeWorkoutViewModelProvider = StateNotifierProvider<ActiveWorkoutViewModel, ActiveWorkoutState>(...);
final historyViewModelProvider = StateNotifierProvider<HistoryViewModel, HistoryState>(...);
final evolutionViewModelProvider = StateNotifierProvider<EvolutionViewModel, EvolutionState>(...);
```

### 9.3 State Immutability

- Todos os states são **immutáveis** (usando `freezed`)
- State updates sempre criam nova instância
- `when()` pattern para UI rendering

```dart
@freezed
class WorkoutState with _$WorkoutState {
  const factory WorkoutState.initial() = _Initial;
  const factory WorkoutState.loading() = _Loading;
  const factory WorkoutState.loaded(List<WorkoutTemplate> templates) = _Loaded;
  const factory WorkoutState.error(String message) = _Error;
}
```

---

## 10. OFFLINE-FIRST STRATEGY

### 10.1 Principles

1. **Local is source of truth** — Tudo começa e termina local
2. **Sync is opportunistic** — Sincroniza com API Python quando há conexão
3. **Conflict resolution** — Last-write-wins (MVP) → Manual (future)
4. **Queue-based sync** — Sync log armazena operações pendentes

### 10.2 Flow

```
User Action
    │
    ▼
Write to Local DB (immediate)
    │
    ▼
Update UI (instant feedback)
    │
    ▼
Log to sync_log table
    │
    ▼
[Background] SyncService checks connectivity
    │
    ├── Online → POST /api/v1/sync/push → Python FastAPI → Mark as synced
    └── Offline → Wait for next connectivity check
```

### 10.3 Connectivity Handling

```dart
class SyncService {
  Future<void> syncPending() async {
    final hasConnection = await _checkConnectivity();
    if (!hasConnection) return;

    final pending = await _getUnsyncedOperations();
    for (final op in pending) {
      try {
        await _pushToCloud(op);
        await _markAsSynced(op.id);
      } catch (e) {
        // Keep for next sync attempt
        _logError(op, e);
      }
    }
  }
}
```

---

## 11. GAMIFICATION SYSTEM

### 11.1 XP System

| Action | XP Awarded |
|--------|-----------|
| Completar 1 treino | 50 XP |
| Completar treino > 45min | +10 XP bônus |
| Completar treino > 60min | +25 XP bônus |
| Streak de 7 dias | +100 XP bônus |
| Streak de 30 dias | +500 XP bônus |
| Nova conquista | +200 XP bônus |
| Recorde pessoal de carga | +50 XP por exercício |

### 11.2 Level Progression

```
Level 1-5:    100 XP por nível
Level 6-10:   200 XP por nível
Level 11-20:  350 XP por nível
Level 21-30:  500 XP por nível
Level 31-50:  750 XP por nível
Level 51+:    1000 XP por nível
```

### 11.3 Level Titles

```
 1: Iniciante
 5: Frequente
10: Dedicado
15: Guerreiro de Ferro
20: Veterano
25: Elite
30: Máquina
40: Titânio
50: Lenda
```

### 11.4 Achievement Categories

| Category | Description | Examples |
|----------|-------------|----------|
| **Streak** | Dias consecutivos | 7, 30, 90, 365 dias |
| **Volume** | Carga acumulada | 1T, 2T, 5T em um treino |
| **Frequency** | Total de treinos | 100, 500, 1000 treinos |
| **PR** | Recordes pessoais | Supina 100kg, Agachamento 120kg |
| **Consistency** | Frequência semanal/mensal | 4x/semana por 1 mês |
| **Milestone** | Marcos especiais | Primeiro treino, 1 ano |

---

## 12. MONETIZATION (IN-APP)

### 12.1 Ad Placement Strategy

| Ad Type | Location | Frequency |
|---------|----------|-----------|
| Banner (bottom) | Home, Treinos, Histórico | Sempre visível (free) |
| Intersticial | Após finalizar treino | 1 a cada 2 treinos |
| Rewarded (future) | Assistir para dobrar XP | Opt-in only |

### 12.2 Premium Paywall Triggers

1. **7-day streak celebration** — Momento de maior engajamento
2. **After hitting PR** — Emoção positiva
3. **Trial day 6 reminder** — Urgência antes do fim do trial
4. **Profile Premium tab** — Acesso direto pelo usuário
5. **Feature gate** — Ao tentar acessar feature Premium

### 12.3 RevenueCat Configuration

```
Entitlements:
└── premium
    ├── Feature: no_ads
    ├── Feature: unlimited_templates
    ├── Feature: unlimited_history
    ├── Feature: advanced_stats
    ├── Feature: cloud_backup
    └── Feature: unlimited_exports

Offerings:
└── default
    ├── monthly: R$ 9,90/mês (primary)
    └── annual: R$ 79,90/ano (save 33%)

Trial: 7 dias grátis (new users only)
```

---

## 13. THIRD-PARTY INTEGRATIONS

### 13.1 Google AdMob

```dart
// Ad units
Banner Ad:
  - Placement: Bottom of Home, Treinos, Histórico
  - Size: Adaptive Banner

Interstitial Ad:
  - Trigger: After finishing workout
  - Frequency: Every 2nd workout
  - Preload: Yes (load on app start)
```

### 13.2 Firebase Analytics

```dart
// Key Events to Track
- app_open
- workout_started
- workout_completed (with duration, volume)
- workout_cancelled
- template_created
- achievement_unlocked
- streak_milestone
- premium_paywall_viewed
- premium_purchased
- ad_impression
- ad_clicked
```

### 13.3 Push Notifications (Future)

```dart
// Notification Types
- Workout reminder (based on user's schedule)
- Streak warning ("Don't break your 6-day streak!")
- Achievement unlocked
- Weekly summary
- Premium trial ending
```

---

## 14. SECURITY & PRIVACY

### 14.1 Data Protection

| Concern | Solution |
|---------|----------|
| Local data | SQLite encrypted (SQLCipher option) |
| User ID | UUID v4, no PII required |
| Preferences | SharedPreferences (non-sensitive only) |
| Cloud sync (future) | HTTPS + JWT tokens |

### 14.2 Privacy Compliance

- **LGPD (Brazil)**: Consentimento explícito para coleta de dados
- **GDPR (EU)**: Direito à exclusão, portabilidade de dados
- **App Store Guidelines**: Privacy policy mandatory

### 14.3 Disclaimer (Mandatory)

Exibido em:
1. **Onboarding** (obrigatório aceitar)
2. **Perfil** (sempre visível)
3. **Configurações** (seção sobre o app)

```
⚠️ Este aplicativo não substitui orientação profissional.
Consulte um educador físico antes de iniciar qualquer atividade.
```

---

## 15. TESTING STRATEGY

### 15.1 Test Pyramid

```
        ┌───────┐
        │  E2E  │    ~5 tests  (Integration tests)
        ├───────┤
       │ Widgets │   ~30 tests  (Widget tests)
       ├─────────┤
      │  Unit    │  ~100 tests (Domain + Data)
      └──────────┘
```

### 15.2 Unit Tests (Priority)

```dart
// Use Cases
✅ FinishWorkoutSession — calculates volume, duration
✅ UpdateStreak — consecutive day logic
✅ CheckAchievements — evaluates all achievement conditions
✅ CalculateXP — XP calculation with bonuses
✅ GetWorkoutHistory — filtering and grouping

// Repositories
✅ WorkoutRepositoryImpl — CRUD operations
✅ ExerciseRepositoryImpl — library queries
```

### 15.3 Widget Tests

```dart
✅ HomeScreen — renders correctly with data
✅ ActiveWorkoutScreen — exercise list, timer
✅ ExerciseCard — states (completed, current, pending)
✅ HistoryList — grouped by date
✅ EvolutionChart — renders with mock data
✅ PremiumPaywall — CTA triggers purchase
```

### 15.4 Integration Tests

```dart
✅ Full workout flow: Start → Log exercises → Finish → Verify in history
✅ Template creation: Create → Add exercises → Save → Verify
✅ Streak logic: Complete workouts on consecutive days → Verify streak count
```

### 15.5 Coverage Target

- **Overall**: > 70%
- **Domain layer**: > 90%
- **Data layer**: > 80%
- **Presentation**: > 50%

---

## 16. CI/CD PIPELINE

### 16.1 Pipeline (Codemagic / GitHub Actions)

```yaml
triggers:
  - push to main
  - pull_request

stages:
  1. Lint & Analyze
     - flutter analyze
     - dart format --set-exit-if-changed
  
  2. Unit Tests
     - flutter test --coverage
  
  3. Widget Tests
     - flutter test test/widget/
  
  4. Build (main branch only)
     - flutter build apk --release
     - flutter build ipa --release
  
  5. Deploy (tagged releases only)
     - Play Store (internal testing)
     - TestFlight
```

### 16.2 Quality Gates

- ❌ Lint errors → Block merge
- ❌ Test failures → Block merge
- ❌ Coverage < 70% → Block merge
- ⚠️ Build warnings → Warn only

---

## 17. ROADMAP

### Phase 1: MVP (Weeks 1-8)

```
Week 1-2: Setup & Core
├── Project scaffolding
├── Riverpod + GoRouter setup
├── Drift database setup
├── Theme & design system
├── Navigation structure
└── Core utilities

Week 3-4: Workout Features
├── Exercise library (80 exercises)
├── Workout template CRUD
├── Active workout screen
├── Exercise check-in flow
├── Timer functionality
└── Workout history

Week 5-6: Gamification
├── Streak system
├── XP & leveling
├── Achievements (10 initial)
├── Home dashboard
└── Profile screen

Week 7: Polish & Ads
├── AdMob integration
├── Animations & micro-interactions
├── Onboarding flow
├── Disclaimer implementation
└── Error states & empty states

Week 8: Testing & Launch
├── Unit & widget tests
├── Integration tests
├── Bug fixes
├── Performance optimization
├── Play Store submission
└── Analytics setup
```

### Phase 2: Retention (Weeks 9-14)

- Push notifications
- Expanded achievements (30 total)
- Advanced charts & filters
- Social sharing
- Onboarding tutorial
- App Store submission

### Phase 3: Premium (Weeks 15-20)

- RevenueCat integration
- Cloud backup (Supabase)
- Advanced statistics
- Multi-device sync
- Unlimited exports

### Phase 4: Growth (Months 6-12)

- Referral program
- Apple Health / Google Fit
- Social feed
- Internationalization
- ASO optimization
- Community templates

### Phase 5: MicroSaaS (Months 12-18)

- Professional marketplace
- Online consultations
- AI progression suggestions
- White-label for gyms
- Professional dashboard

---

## 📎 APPENDIX

### A. Exercise Library (Initial 80)

```
PEITO (10)
├── Supina Reta com Barra
├── Supina Reta com Halteres
├── Supina Inclinada com Barra
├── Supina Inclinada com Halteres
├── Supina Declinada com Barra
├── Crucifixo Reto com Halteres
├── Crucifixo Inclinado com Halteres
├── Crossover Polia Alta
├── Crossover Polia Baixa
└── Peck Deck (Voador)

COSTAS (10)
├── Puxada Frontal Aberta
├── Puxada Frontal Fechada
├── Puxada Supinada
├── Remada Curvada com Barra
├── Remada Curvada Supinada
├── Remada Unilateral com Halter
├── Remada Cavalinho
├── Remada Baixa (Triângulo)
├── Remada Sentada (Polia)
└── Pullover com Halter

PERNAS - QUADRÍCEPS (8)
├── Agachamento Livre
├── Agachamento no Smith
├── Agachamento Frontal
├── Leg Press 45°
├── Leg Press Horizontal
├── Cadeira Extensora
├── Agachamento Búlgaro
└── Agachamento Hack

PERNAS - POSTERIOR (6)
├── Mesa Flexora
├── Cadeira Flexora
├── Stiff
├── Levantamento Terra Romeno
├── Flexão Nórdica
└── Good Morning

PERNAS - PANTURRILHA (3)
├── Panturrilha em Pé (Máquina)
├── Panturrilha Sentado
├── Panturrilha no Leg Press

OMBROS (8)
├── Desenvolvimento com Halteres
├── Desenvolvimento com Barra
├── Desenvolvimento Máquina
├── Elevação Lateral
├── Elevação Frontal
├── Crucifixo Inverso
├── Face Pull
└── Remada Alta

BÍCEPS (6)
├── Rosca Direta com Barra
├── Rosca Direta com Halteres
├── Rosca Martelo
├── Rosca Scott
├── Rosca Polia Baixa
└── Rosca Concentrada

TRÍCEPS (6)
├── Tríceps Pulley (Corda)
├── Tríceps Pulley (Barra)
├── Tríceps Testa
├── Tríceps Francês
├── Mergulho na Máquina
└── Supino Fechado

CORE (6)
├── Abdominal Crunch
├── Abdominal Infra
├── Prancha Isométrica
├── Abdominal Oblíquo
├── Russian Twist
└── Ab Wheel

FULL BODY / COMPOSTOS (5)
├── Levantamento Terra
├── Clean & Press
├── Thruster
├── Burpee
└── Kettlebell Swing

CARDIO (6)
├── Esteira
├── Bicicleta Ergométrica
├── Elíptico
├── Remo Ergômetro
├── Escada
└── Pular Corda
```

### B. Achievement Definitions (Initial 10)

| Code | Name | Description | Category |
|------|------|-------------|----------|
| `first_step` | Primeiro Passo | Completou 1 treino | Streak |
| `perfect_week` | Semana Perfeita | 7 dias seguidos | Streak |
| `century` | Centenário | 100 treinos completados | Frequency |
| `one_ton` | Tonelada | 1.000kg em um treino | Volume |
| `iron_supina` | Ferro | Supina 100kg | PR |
| `consistent` | Consistente | 4x/semana por 1 mês | Consistency |
| `early_bird` | Madrugador | Treinou antes das 7h | Milestone |
| `night_owl` | Coruja | Treinou depois das 21h | Milestone |
| `marathon` | Maratona | Treino de 90+ minutos | Milestone |
| `weekend_warrior` | Guerreiro de FDS | Treinou no sábado e domingo | Consistency |

### C. Level Title Progression

```
 1 → Iniciante
 2 → Frequente
 3 → Frequente
 4 → Frequente
 5 → Frequente
 6 → Dedicado
 7 → Dedicado
 8 → Dedicado
 9 → Dedicado
10 → Dedicado
11 → Guerreiro de Ferro
12 → Guerreiro de Ferro
13 → Guerreiro de Ferro
14 → Guerreiro de Ferro
15 → Guerreiro de Ferro
16 → Veterano
17 → Veterano
18 → Veterano
19 → Veterano
20 → Veterano
21 → Elite
...
30 → Máquina
...
40 → Titânio
...
50 → Lenda
```

---

**Document Version:** 3.0 — White-Label Implemented
**Last Updated:** 2026-04-12
**Author:** IronLog Architecture Team
**Status:** ✅ White-Label & Tenant Config Implemented
