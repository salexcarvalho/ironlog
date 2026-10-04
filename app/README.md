# 📱 IronLog App

> **Registre. Evolua. Supere-se.**
>
> O app mais simples e rápido para registrar treinos de musculação.
>
> Flutter + Riverpod + Drift (SQLite) + Clean Architecture

[![Flutter](https://img.shields.io/badge/Flutter-3.27+-02569B?logo=flutter)](https://flutter.dev)
[![Dart](https://img.shields.io/badge/Dart-3.6+-0175C2?logo=dart)](https://dart.dev)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

---

## ✨ Features

### ⚡ Registro Ultra-Rápido
- Registre exercícios em **2 toques**
- Timer automático de treino
- Templates personalizáveis
- Biblioteca com **80+ exercícios**

### 📊 Acompanhamento de Evolução
- Gráficos de progressão de carga
- Histórico por dia/semana/mês
- Filtros avançados por grupo muscular, exercício e data
- Volume total por treino

### 🔥 Gamificação
- **Streaks** — dias consecutivos
- **Níveis e XP** — sistema de progressão
- **Conquistas** — 30 marcos para desbloquear
- Títulos de nível (Iniciante → Lenda)

### 🔁 Retention (Phase 2)
- Push notifications com preferências persistidas
- Tutorial de onboarding exibido uma vez (com opção de pular)
- Social sharing do treino e evolução
- Exportação de treino em PDF

### 💎 Premium + Cloud (implementado em código; validação E2E pendente)
- Tela premium com fluxo de assinar/restaurar (app-side)
- Gating de estatísticas avançadas para usuários free
- Integração base com RevenueCat via provider configurável
- Serviço de cloud sync e resolução de conflitos (validação final pendente)

### 📴 Offline-First
- Funciona **100% sem internet**
- Dados salvos localmente (SQLite/Drift)
- Sincronização com nuvem disponível quando habilitada via `dart-define`

### 🎨 Design
- Dark mode nativo
- Cores energéticas por grupo muscular
- Interface minimalista

---

## 🚀 Getting Started

### Prerequisites

- [Flutter SDK](https://flutter.dev/docs/get-started/install) 3.27+
- [Dart SDK](https://dart.dev/get-dart) 3.6+
- Android Studio / VS Code
- Android SDK (API 24+) ou Xcode (iOS 13+)

### Setup

```bash
cd app

# Instalar dependências
flutter pub get

# Gerar código (Drift, Freezed)
dart run build_runner build --delete-conflicting-outputs

# Rodar o app
flutter run

# Rodar com variáveis de ambiente (API + RevenueCat)
flutter run --dart-define-from-file=env/dev.json
```

### Configuração da API (Cloud Sync)

O app usa variáveis de ambiente de build (`dart-define`) para bootstrap do sync:

- `ENABLE_CLOUD_SYNC` (`true|false`)
- `API_BASE_URL` (ex.: `http://localhost:8000`)
- `API_AUTH_TOKEN` (JWT Bearer)
- `API_SYNC_PREMIUM` (`true|false`, libera sync no bootstrap local)

Arquivo exemplo: [env/dev.json.example](env/dev.json.example) (copie para `env/dev.json`, que é ignorado pelo git)

Observações de URL:
- Linux desktop/WSL: `http://localhost:8000`
- Android emulator: `http://10.0.2.2:8000`

### Status de ambiente local (WSL)

No ambiente atual, comandos Flutter podem falhar por SDK inconsistente (toolchain Windows em path WSL sem `dart` Linux em `cache/dart-sdk/bin/dart`).
Após corrigir o SDK local, executar:

```bash
flutter pub get
dart run build_runner build --delete-conflicting-outputs
flutter analyze
flutter test
```

### Build Commands

```bash
# Development
flutter run
flutter run --profile

# Android release
flutter build appbundle --release

# iOS release
flutter build ipa --release

# Run tests
flutter test

# Analyze code
flutter analyze

# Format code
dart format .
```

---

## 📁 Project Structure

```
lib/
├── core/                          # Shared module
│   ├── constants/                 # Exercise library, colors, spacing
│   ├── errors/                    # Failure classes
│   ├── theme/                     # Design system
│   ├── types/                     # Type aliases
│   └── utils/                     # Utilities (unit conversion)
│
├── features/                      # Feature modules
│   ├── evolution/
│   │   └── presentation/
│   │       └── screens/
│   │           └── evolution_screen.dart    ← Progress charts
│   ├── gamification/
│   │   ├── data/repositories/
│   │   │   └── gamification_repository_impl.dart
│   │   ├── domain/
│   │   │   ├── entities/gamification.dart
│   │   │   └── repositories/gamification_repository.dart
│   │   └── presentation/screens/
│   │       └── achievements_screen.dart     ← Achievements
│   ├── history/
│   │   └── presentation/screens/
│   │       └── history_screen.dart          ← Workout history
│   ├── home/
│   │   └── presentation/
│   │       ├── screens/home_screen.dart     ← Dashboard
│   │       └── viewmodels/home_viewmodel.dart
│   ├── onboarding/
│   │   └── presentation/screens/
│   │       └── onboarding_screen.dart       ← Profile setup
│   ├── profile/
│   │   ├── data/repositories/
│   │   │   └── user_profile_repository_impl.dart
│   │   ├── domain/
│   │   │   ├── entities/user_profile.dart
│   │   │   └── repositories/user_profile_repository.dart
│   │   └── presentation/screens/
│   │       └── profile_screen.dart          ← User settings
│   └── workouts/
│       ├── data/repositories/               ← 3 repository implementations
│       ├── domain/
│       │   ├── entities/                    ← 3 entities
│       │   └── repositories/                ← 3 interfaces
│       └── presentation/screens/            ← 3 screens
│           ├── active_workout_screen.dart   ← Active workout logging
│           ├── exercise_library_screen.dart ← Browse/search exercises
│           └── workout_templates_screen.dart ← Template CRUD
│
└── shared/                        # Shared infrastructure
    ├── database/
    │   └── app_database.dart      ← Drift (11 tables)
    ├── di/
    │   └── providers.dart         ← Riverpod DI
    └── router/
        └── app_router.dart        ← GoRouter + onboarding guard
```

**Total: 25 arquivos Dart**

---

## 🗄️ Database

### Local (SQLite via Drift)

| Tabela | Descrição |
|--------|-----------|
| `user_profile` | Perfil do usuário |
| `muscle_groups` | 8 grupos musculares |
| `exercises` | 80 exercícios pré-carregados |
| `workout_templates` | Planos de treino salvos |
| `workout_template_exercises` | Exercícios por template |
| `workout_sessions` | Treinos completados |
| `workout_session_exercises` | Detalhes por exercício |
| `achievements` | 30 conquistas (catálogo expandido) |
| `user_achievements` | Conquistas desbloqueadas |
| `streaks` | Tracking de streaks |
| `user_levels` | XP e nível do usuário |

### Seed Data

- **8 muscle groups** inseridos no `onCreate`
- **80 exercises** inseridos via `seedExercises()`
- **30 achievements** inseridos via `seedAchievements()`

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
| Nova conquista | +200 |

### Level Titles

| Nível | Título |
|-------|--------|
| 1-5 | Iniciante |
| 6-10 | Soldado de Ferro |
| 11-20 | Guerreiro de Ferro |
| 21-30 | Cavaleiro de Ferro |
| 31+ | Lenda de Ferro |

### 30 Conquistas (Phase 2)

- **Streaks (5):** `first_step`, `perfect_week`, `marathon_streak`, `unstoppable`, `legend`
- **Volume (5):** `half_ton`, `one_ton`, `two_tons`, `truck`, `mountain`
- **PRs (5):** `iron_supina`, `titan_squat`, `diamond_deadlift`, `pr_hunter`, `pr_master`
- **Frequência (5):** `century`, `warrior`, `immortal`, `consistent`, `machine`
- **Timing (5):** `early_bird`, `night_owl`, `weekend_warrior`, `holiday_hero`, `new_year_new_me`
- **Especiais (5):** `marathon`, `quickie`, `variety_seeker`, `loyalist`, `ambassador`

---

## 🏗️ Architecture

```
┌───────────────────────────────────────────┐
│           PRESENTATION (UI)                │
│  Flutter Widgets → ViewModels (Riverpod)   │
└──────────────────┬────────────────────────┘
                   │
┌──────────────────▼────────────────────────┐
│              DOMAIN (Pure Dart)            │
│  Entities → Use Cases → Repositories       │
└──────────────────┬────────────────────────┘
                   │
┌──────────────────▼────────────────────────┐
│              DATA                          │
│  Repository Impl → Drift Data Source       │
└──────────────────┬────────────────────────┘
                   │
┌──────────────────▼────────────────────────┐
│          INFRASTRUCTURE                    │
│  SQLite (Drift) → SharedPreferences        │
└───────────────────────────────────────────┘
```

**Key decisions:**
- **Clean Architecture** — separação clara de responsabilidades
- **Feature-based structure** — módulos independentes
- **Offline-first** — banco local é fonte primária de dados
- **Riverpod** — state management + dependency injection
- **Drift** — SQLite type-safe com code generation

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Framework** | Flutter 3.27+ |
| **State Management** | Riverpod 2.x |
| **Navigation** | GoRouter |
| **Local Database** | Drift (SQLite) |
| **Code Generation** | Freezed, json_serializable, build_runner |
| **Charts** | fl_chart |
| **Functional** | dartz (Either monad) |
| **Utilities** | uuid, intl, equatable |

### Future (Phase 3+)

| Layer | Technology |
|-------|-----------|
| **Ads** | Google Mobile Ads (AdMob) |
| **IAP** | RevenueCat (em andamento) |
| **Analytics** | Firebase Analytics |
| **Crash Reporting** | Firebase Crashlytics |
| **Cloud Sync** | IronLog API (FastAPI, em andamento) |

---

## 📐 Router & Navigation

### Bottom Navigation (5 tabs)

| Tab | Route | Screen |
|-----|-------|--------|
| 🏠 Home | `/home` | Dashboard |
| 💪 Treinos | `/workouts` | Template list |
| 📊 Histórico | `/history` | Workout history |
| 📈 Evolução | `/evolution` | Progress charts |
| 👤 Perfil | `/profile` | Settings + stats |

### Full-screen Routes

| Route | Screen |
|-------|--------|
| `/onboarding` | Profile setup + disclaimer |
| `/workout/active/:id` | Active workout logging |

### Router Guards

- **Onboarding guard** — Redireciona para `/onboarding` se usuário não completou setup
- `hasSeenOnboardingProvider` controla o estado

---

## 🔧 Development

### Code Generation

```bash
# Gerar Drift + Freezed
dart run build_runner build --delete-conflicting-outputs

# Watch mode
dart run build_runner watch --delete-conflicting-outputs
```

### Linting

```bash
# Analyze
flutter analyze

# Format
dart format .
```

### Testing

```bash
# All tests
flutter test

# Unit tests
flutter test test/unit/

# Widget tests
flutter test test/widget/

# With coverage
flutter test --coverage
```

**Coverage targets:**
- Domain layer: > 90%
- Data layer: > 80%
- Overall: > 70%

---

## 🗺️ Roadmap

### Phase 1: MVP ✅

- [x] Project architecture & documentation
- [x] Core features (onboarding, templates, logging)
- [x] Gamification (streaks, XP, achievements)
- [x] Exercise library (80 exercises)
- [x] Evolution charts (fl_chart)
- [x] Workout history
- [x] Profile management
- [x] Router guards
- [x] kg/lbs conversion
- [ ] AdMob integration (Phase 1.5)
- [ ] Tests (unit + widget)

### Phase 2: Retention ✅

- [x] Push notifications
- [x] Advanced charts
- [x] Social sharing
- [x] Onboarding tutorial
- [x] Exportação em PDF
- [x] Filtros avançados de histórico
- [x] Catálogo de 30 conquistas

### Phase 3: Premium + Cloud 🟡

- [x] RevenueCat subscriptions (base app-side)
- [x] Advanced statistics com gating premium
- [x] Tela premium com purchase/restore
- [ ] Cloud backup & sync E2E
- [ ] Multi-device sync

### Phase 4: Growth ✅

- [x] Referral program (API + tela de indicação e resgate)
- [x] Apple Health / Google Fit (integração no app)
- [x] Community features (feed + templates populares)
- [x] Internationalization (PT/EN/ES com seletor no perfil)

### Phase 5: MicroSaaS ✅

- [x] Professional marketplace (listagem + dashboard profissional)
- [x] Online consultations (contratos + chat + link de chamada)
- [x] AI progression suggestions (AI Coach com base em histórico)
- [x] AI plateau detection (detecção de platô por 1RM/volume)
- [x] White-label para academias (configuração por slug)

---

## 📦 Dependencies

### Production

| Package | Purpose |
|---------|---------|
| `flutter_riverpod` | State management & DI |
| `go_router` | Navigation |
| `drift` | SQLite database |
| `freezed_annotation` | Immutable classes |
| `dartz` | Either monad (error handling) |
| `fl_chart` | Charts |
| `uuid` | Unique IDs |
| `intl` | Date formatting |
| `equatable` | Value equality |
| `flutter_screenutil` | Responsive sizing |
| `path_provider` | File paths |
| `shared_preferences` | Local storage |

### Development

| Package | Purpose |
|---------|---------|
| `build_runner` | Code generation |
| `freezed` | Code generation |
| `json_serializable` | JSON serialization |
| `riverpod_generator` | Riverpod codegen |
| `drift_dev` | Database codegen |
| `flutter_lints` | Linting rules |
| `mocktail` | Testing mocks |

---

## ⚠️ Disclaimer

> **Este aplicativo não substitui orientação profissional.**
> Consulte um educador físico antes de iniciar qualquer atividade.

---

## 📄 License

MIT License — see LICENSE file.

---

<div align="center">

**IronLog** — *Registre. Evolua. Supere-se.*

Made with ❤️ for the fitness community

</div>
