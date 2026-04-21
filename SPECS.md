# 📐 TECHNICAL SPECIFICATIONS — IRONLOG

> **Version:** 2.1 (Phase 1-5 + Hardening P0-P2 + Dashboard S1-S11)
> **Date:** 2026-04-10
> **Status:** ✅ Fases 1-5 completas | ✅ Hardening API P0-P2 | ✅ Dashboard & Compliance implementado em código | 🚧 Go-live validation
> **Audience:** Engineering Team

[📊 Ver STATUS.md para progresso completo](STATUS.md)

---

## 1. DEVELOPMENT ENVIRONMENT

### 1.1 Requirements

| Component | Version | Notes |
|-----------|---------|-------|
| **Flutter SDK** | 3.27+ | Stable channel |
| **Dart SDK** | 3.6+ | Bundled with Flutter |
| **Android Studio** | 2024.2+ | For Android development |
| **Xcode** | 15.0+ | For iOS development (macOS only) |
| **Java JDK** | 17+ | For Android builds |
| **Android SDK** | API 34 | Target SDK |
| **Android Min SDK** | API 24 | Android 7.0 |
| **iOS Min Version** | 13.0 | iOS 13.0 |

### 1.2 IDE Setup

```
VS Code Extensions:
├── Dart Code (Dart-Code.dart-code)
├── Flutter (Dart-Code.flutter)
└── Error Lens (for inline errors)

Android Studio Plugins:
├── Flutter
└── Dart
```

### 1.3 Project Initialization

```bash
# Create project
flutter create ironlog \
  --org com.ironlog \
  --project-name ironlog \
  --platforms android,ios

# Navigate
cd ironlog

# Get dependencies
flutter pub get

# Generate code (Drift, Freezed, etc.)
dart run build_runner build --delete-conflicting-outputs

# Verify setup
flutter doctor
flutter analyze
flutter test
```

---

## 2. DEPENDENCIES

### 2.1 pubspec.yaml

```yaml
name: ironlog
description: "IronLog — Registre. Evolua. Supere-se."
publish_to: 'none'
version: 1.0.0+1

environment:
  sdk: ^3.6.0
  flutter: ">=3.27.0 <4.0.0"

dependencies:
  flutter:
    sdk: flutter

  # ── State Management & DI ──
  flutter_riverpod: ^2.6.1
  riverpod_annotation: ^2.6.1

  # ── Routing ──
  go_router: ^14.6.2

  # ── Code Generation ──
  freezed_annotation: ^2.4.4
  json_annotation: ^4.9.0

  # ── Database ──
  drift: ^2.22.0
  sqlite3_flutter_libs: ^0.5.27

  # ── Storage ──
  shared_preferences: ^2.3.3
  path_provider: ^2.1.5
  path: ^1.9.0

  # ── UI Components ──
  fl_chart: ^0.69.2
  lucide_icons: ^0.25.0
  flutter_animate: ^4.5.2
  flutter_screenutil: ^5.9.3
  cached_network_image: ^3.4.1

  # ── Utilities ──
  uuid: ^4.5.1
  intl: ^0.19.0
  collection: ^1.19.0
  dartz: ^0.10.1
  equatable: ^2.0.7

  # ── Monetization ──
  google_mobile_ads: ^5.1.0
  purchases_flutter: ^8.4.0  # RevenueCat

  # ── Connectivity ──
  connectivity_plus: ^6.1.1

  # ── Analytics ──
  firebase_analytics: ^11.3.6
  firebase_crashlytics: ^4.2.0

  # ── Notifications ──
  flutter_local_notifications: ^18.0.1

  # ── Device Info ──
  device_info_plus: ^11.2.0

  # ── Permissions ──
  permission_handler: ^11.3.1

dev_dependencies:
  flutter_test:
    sdk: flutter
  integration_test:
    sdk: flutter

  # ── Linting ──
  flutter_lints: ^5.0.0

  # ── Code Generation ──
  build_runner: ^2.4.13
  freezed: ^2.5.7
  json_serializable: ^6.8.0
  riverpod_generator: ^2.6.2
  drift_dev: ^2.22.0

  # ── Testing ──
  mocktail: ^1.0.4
  fake_async: ^1.3.1

flutter:
  uses-material-design: true

  assets:
    - assets/icons/
    - assets/images/
    - assets/fonts/

  fonts:
    - family: Inter
      fonts:
        - asset: assets/fonts/Inter-Regular.ttf
        - asset: assets/fonts/Inter-Medium.ttf
          weight: 500
        - asset: assets/fonts/Inter-SemiBold.ttf
          weight: 600
        - asset: assets/fonts/Inter-Bold.ttf
          weight: 700
```

### 2.2 build.yaml

```yaml
targets:
  $default:
    builders:
      drift_dev:
        options:
          store_date_time_values_as_text: true
          sql:
            dialect: sqlite
            options:
              version: "3.38"
              modules:
                - fts5
                - json1

      freezed:
        options:
          union_key: type
          union_value_case: pascal

      json_serializable:
        options:
          explicit_to_json: true
          include_if_null: false
```

### 2.3 analysis_options.yaml

```yaml
include: package:flutter_lints/flutter.yaml

linter:
  rules:
    # Errors
    avoid_print: true
    avoid_unnecessary_containers: true
    no_logic_in_create_state: false
    prefer_const_constructors: true
    prefer_const_constructors_in_immutables: true
    prefer_const_declarations: true
    prefer_const_literals_to_create_immutables: true
    use_key_in_widget_constructors: true

    # Style
    prefer_single_quotes: true
    sort_constructors_first: true
    sort_unnamed_constructors_first: true
    always_declare_return_types: true
    prefer_relative_imports: true
    directives_ordering: true
    unnecessary_await_in_return: true

    # Design
    prefer_final_fields: true
    prefer_final_in_for_each: true
    prefer_final_locals: true
    avoid_catches_without_on_clauses: false  # We catch Exception intentionally
    one_member_abstracts: false  # Interfaces are valid

    # Performance
    prefer_int_literals: false  # Readability over micro-optimization
    avoid_redundant_argument_values: true

analyzer:
  exclude:
    - "**/*.g.dart"
    - "**/*.freezed.dart"
    - "lib/generated/**"
  errors:
    invalid_annotation_target: ignore  # freezed/json_serializable
```

---

## 3. DATABASE SPECIFICATIONS

### 3.1 Drift Table Definitions

```dart
// lib/shared/database/tables/users.dart
class Users extends Table {
  TextColumn get id => text()();
  TextColumn get name => text()();
  TextColumn get email => text().nullable()();
  TextColumn get avatarUrl => text().nullable()();
  IntColumn get weeklyGoal => integer().withDefault(const Constant(4))();
  TextColumn get unitSystem => text().withDefault(const Constant('kg'))();
  BoolColumn get isPremium => boolean().withDefault(const Constant(false))();
  DateTimeColumn get createdAt => dateTime()();
  DateTimeColumn get updatedAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};
}

// lib/shared/database/tables/exercises.dart
class Exercises extends Table {
  TextColumn get id => text()();
  TextColumn get name => text()();
  TextColumn get muscleGroupId => text().nullable().references(MuscleGroups, #id)();
  BoolColumn get isCustom => boolean().withDefault(const Constant(false))();
  TextColumn get userId => text().nullable().references(Users, #id)();
  DateTimeColumn get createdAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};
}

// lib/shared/database/tables/workout_sessions.dart
class WorkoutSessions extends Table {
  TextColumn get id => text()();
  TextColumn get userId => text()();
  TextColumn get templateId => text().nullable().references(WorkoutTemplates, #id)();
  TextColumn get name => text()();
  DateTimeColumn get startedAt => dateTime()();
  DateTimeColumn get finishedAt => dateTime().nullable()();
  IntColumn get durationMinutes => integer().nullable()();
  RealColumn get totalVolumeKg => real().withDefault(const Constant(0.0))();
  TextColumn get notes => text().nullable()();
  BoolColumn get isSynced => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {id};

  @override
  List<String> get customConstraints => [
    'FOREIGN KEY (userId) REFERENCES users(id)',
  ];
}

// lib/shared/database/tables/workout_session_exercises.dart
class WorkoutSessionExercises extends Table {
  TextColumn get id => text()();
  TextColumn get sessionId => text().references(WorkoutSessions, #id)();
  TextColumn get exerciseId => text().references(Exercises, #id)();
  RealColumn get weightKg => real().nullable()();
  IntColumn get reps => integer().nullable()();
  IntColumn get sets => integer().nullable()();
  IntColumn get orderIndex => integer()();
  TextColumn get notes => text().nullable()();
  BoolColumn get isCompleted => boolean().withDefault(const Constant(true))();

  @override
  Set<Column> get primaryKey => {id};
}

// lib/shared/database/tables/streaks.dart
class Streaks extends Table {
  TextColumn get id => text()();
  TextColumn get userId => text()();
  IntColumn get currentStreak => integer().withDefault(const Constant(0))();
  IntColumn get longestStreak => integer().withDefault(const Constant(0))();
  DateTimeColumn get lastWorkoutDate => dateTime().nullable()();
  DateTimeColumn get updatedAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};

  @override
  List<String> get customConstraints => [
    'UNIQUE(userId)',
  ];
}

// lib/shared/database/tables/user_levels.dart
class UserLevels extends Table {
  TextColumn get id => text()();
  TextColumn get userId => text()();
  IntColumn get level => integer().withDefault(const Constant(1))();
  IntColumn get xp => integer().withDefault(const Constant(0))();
  TextColumn get title => text().nullable()();
  DateTimeColumn get updatedAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};

  @override
  List<String> get customConstraints => [
    'UNIQUE(userId)',
  ];
}
```

### 3.2 Database Seeding

```dart
// lib/core/constants/exercise_library.dart
class ExerciseLibrary {
  static const List<ExerciseSeed> all = [
    // Muscle Groups
    MuscleGroupSeed('mg_chest', 'Peito', '#FF6B35', 'heart'),
    MuscleGroupSeed('mg_back', 'Costas', '#2196F3', 'arrow_left'),
    MuscleGroupSeed('mg_legs', 'Pernas', '#4CAF50', 'footprints'),
    MuscleGroupSeed('mg_shoulders', 'Ombros', '#9C27B0', 'shield'),
    MuscleGroupSeed('mg_biceps', 'Bíceps', '#E91E63', 'arm-flexed'),
    MuscleGroupSeed('mg_triceps', 'Tríceps', '#FF9800', 'arm-flexed'),
    MuscleGroupSeed('mg_core', 'Core', '#607D8B', 'circle'),
    MuscleGroupSeed('mg_cardio', 'Cardio', '#F44336', 'flame'),

    // Chest Exercises
    ExerciseSeed('ex_bench_barbell', 'Supina Reta com Barra', 'mg_chest'),
    ExerciseSeed('ex_bench_dumbbell', 'Supina Reta com Halteres', 'mg_chest'),
    ExerciseSeed('ex_incline_barbell', 'Supina Inclinada com Barra', 'mg_chest'),
    ExerciseSeed('ex_incline_dumbbell', 'Supina Inclinada com Halteres', 'mg_chest'),
    ExerciseSeed('ex_decline_barbell', 'Supina Declinada com Barra', 'mg_chest'),
    ExerciseSeed('ex_fly_dumbbell', 'Crucifixo com Halteres', 'mg_chest'),
    ExerciseSeed('ex_cable_crossover', 'Crossover', 'mg_chest'),
    ExerciseSeed('ex_pec_deck', 'Peck Deck (Voador)', 'mg_chest'),
    ExerciseSeed('ex_push_up', 'Flexão de Braço', 'mg_chest'),
    ExerciseSeed('ex_chest_press', 'Chest Press Máquina', 'mg_chest'),

    // Back Exercises
    ExerciseSeed('ex_lat_pulldown', 'Puxada Frontal', 'mg_back'),
    ExerciseSeed('ex_close_grip_pulldown', 'Puxada Frontal Fechada', 'mg_back'),
    ExerciseSeed('ex_reverse_pulldown', 'Puxada Supinada', 'mg_back'),
    ExerciseSeed('ex_barbell_row', 'Remada Curvada com Barra', 'mg_back'),
    ExerciseSeed('ex_underhand_row', 'Remada Curvada Supinada', 'mg_back'),
    ExerciseSeed('ex_dumbbell_row', 'Remada Unilateral com Halter', 'mg_back'),
    ExerciseSeed('ex_tbar_row', 'Remada Cavalinho', 'mg_back'),
    ExerciseSeed('ex_seated_row', 'Remada Baixa (Triângulo)', 'mg_back'),
    ExerciseSeed('ex_cable_row', 'Remada Sentada (Polia)', 'mg_back'),
    ExerciseSeed('ex_dumbbell_pullover', 'Pullover com Halter', 'mg_back'),

    // ... (80 total exercises)
  ];
}
```

### 3.3 Database Indexes (Migration)

```dart
@override
MigrationStrategy get migration => MigrationStrategy(
  onCreate: (Migrator m) async {
    await m.createAll();

    // Create indexes
    await m.createIndex(Index(
      'idx_sessions_user_date',
      on: workoutSessions,
      columns: [workoutSessions.userId, workoutSessions.startedAt],
      unique: false,
    ));

    await m.createIndex(Index(
      'idx_session_exercises_session',
      on: workoutSessionExercises,
      columns: [workoutSessionExercises.sessionId],
      unique: false,
    ));

    await m.createIndex(Index(
      'idx_template_exercises_template',
      on: workoutTemplateExercises,
      columns: [workoutTemplateExercises.templateId],
      unique: false,
    ));
  },
  onUpgrade: (Migrator m, int from, int to) async {
    if (from < 2) {
      // Future migration steps
    }
  },
);
```

---

## 4. DASHBOARD WEB + MANAGEMENT/API SPECIFICATIONS

### 4.1 Dashboard Web Stack (New Product)

```txt
dashboard/
├── src/
│   ├── app/                  # bootstrap, providers, router
│   ├── modules/              # feature-first modules
│   ├── shared/               # UI kit, hooks, utils, auth
│   ├── infra/                # axios client, query adapters
│   └── test/                 # unit + integration + e2e helpers
├── public/
└── vite.config.ts
```

Stack base:

- `Vite + React + TypeScript`
- `React Router`
- `TanStack Query`
- `Axios`
- `React Hook Form + Zod`
- UI kit compartilhável (`shared/ui`)

Conventions:

- módulo por domínio (`management`, `privacy`, `social`, `consultations`);
- hooks nomeados por caso de uso (`useGymMembersQuery`, `usePrivacyRequestsQuery`);
- validação de payload obrigatória na borda (forms + API adapters).

### 4.2 New API Surface

Endpoints principais (namespace v1):

```txt
/management/*
  GET    /management/overview
  GET    /management/gyms/{gym_id}/members
  PATCH  /management/gyms/{gym_id}/members/{membership_id}
  GET    /management/consultations/metrics

/privacy/*
  POST   /privacy/requests
  GET    /privacy/requests
  GET    /privacy/requests/{request_id}
  POST   /privacy/requests/{request_id}/process

/social/*
  GET    /social/leaderboard?gym_id=&period=weekly|monthly
  GET    /social/preferences
  PUT    /social/preferences
  POST   /social/moderation/reports
  POST   /social/moderation/reports/{report_id}/resolve
```

### 4.3 Data Model Additions

| Table | Description | Core Columns |
|-------|-------------|--------------|
| `gyms` | Tenants de academia | `id`, `name`, `slug`, `status`, `created_at` |
| `gym_memberships` | Vínculo usuário-academia-papel | `id`, `user_id`, `gym_id`, `role`, `is_active` |
| `permissions` | Capacidades granulares por papel | `id`, `role`, `resource`, `action` |
| `social_preferences` | Consentimentos sociais por tenant | `id`, `user_id`, `gym_id`, `ranking_opt_in`, `share_opt_in` |
| `leaderboard_snapshots` | Snapshot de ranking por período | `id`, `gym_id`, `period`, `user_id`, `score`, `position` |
| `privacy_requests` | Requisições LGPD | `id`, `user_id`, `request_type`, `status`, `sla_due_at` |
| `audit_logs` | Auditoria operacional | `id`, `actor_user_id`, `gym_id`, `action`, `payload`, `created_at` |
| `content_reports` | Moderação de conteúdo/social | `id`, `reporter_user_id`, `gym_id`, `reason`, `status` |
| `consultation_slots` | Agenda operacional | `id`, `professional_user_id`, `gym_id`, `starts_at`, `status` |

### 4.4 Authorization Contract

Regra de autorização:

```txt
ALLOW when:
  authenticated_user
  AND gym_id in token claims or explicit membership
  AND permission(resource, action) granted by role
```

Resposta padrão da API de gestão:

```json
{
  "success": true,
  "data": {},
  "meta": {
    "tenantId": "gym_123",
    "role": "gym_manager",
    "permissions": ["members.read", "members.write", "leaderboard.read"]
  }
}
```

### 4.5 Ranking Specification

Períodos suportados:

- `weekly`
- `monthly`

Fórmula inicial (`score_v1`):

```txt
score = min(weekly_volume_points, cap_volume)
      + consistency_points
      + challenge_bonus
      - penalties
```

Regras:

- `cap_volume` evita distorção por volume extremo;
- invalidação de score em caso de evento duplicado/fraudado;
- apenas usuários `ranking_opt_in=true` participam;
- snapshots versionados para rastreabilidade.

### 4.6 LGPD Operational Specification

Direitos suportados:

- acesso
- correção
- exclusão
- portabilidade
- anonimização

SLA operacional interno (referência):

- triagem inicial: até 2 dias úteis;
- execução padrão: até 15 dias corridos;
- casos complexos: extensão formal com justificativa auditável.

Retenção:

- logs de auditoria retidos conforme política legal;
- dados elegíveis para exclusão/anônimização processados por job agendado;
- exportação e deleção com idempotência por `request_id`.

### 4.7 Quality Gates (Dashboard + API)

Cobertura mínima de testes:

- Unit tests: regras de RBAC, score e validações de privacy requests.
- Integration tests: isolamento por tenant e contratos `/management/*`, `/privacy/*`, `/social/*`.
- E2E tests: login -> troca de tenant -> operação de gestão -> auditoria -> fluxo LGPD.

Bloqueadores de release:

- qualquer violação de isolamento tenant;
- endpoint de gestão sem verificação de permissão;
- fluxo LGPD sem audit trail.

### 4.8 Traceability Matrix (PDR -> Architecture -> Specs)

| PDR Requirement | Architecture Mapping | Specs Mapping |
|-----------------|----------------------|---------------|
| FR-090 (dashboard separado) | `ARCHITECTURE.md` §1.4, §16.1 | `SPECS.md` §4.1 |
| FR-091 (RBAC + `gym_id`) | `ARCHITECTURE.md` §16.1, §16.5 | `SPECS.md` §4.2, §4.4 |
| FR-092 (multi-academia profissional) | `ARCHITECTURE.md` §16.2 | `SPECS.md` §4.3 |
| FR-093/FR-094 (ranking opt-in por período) | `ARCHITECTURE.md` §16.3 | `SPECS.md` §4.2, §4.5 |
| FR-095 (direitos LGPD) | `ARCHITECTURE.md` §16.4 | `SPECS.md` §4.2, §4.6 |
| FR-096 (auditabilidade) | `ARCHITECTURE.md` §16.4, §16.5 | `SPECS.md` §4.3, §4.6, §4.7 |
| FR-097 (retenção/anônimização) | `ARCHITECTURE.md` §16.4 | `SPECS.md` §4.6 |

---

## 5. STATE SPECIFICATIONS

### 5.1 Home State

```dart
@freezed
class HomeState with _$HomeState {
  const factory HomeState.initial() = _HomeInitial;
  const factory HomeState.loading() = _HomeLoading;
  const factory HomeState.loaded({
    required String userName,
    required int currentStreak,
    required int longestStreak,
    required int level,
    required String levelTitle,
    required int xp,
    required int xpToNextLevel,
    required int weeklyGoal,
    required int weeklyProgress,
    required int totalWorkouts,
    required double totalVolumeKg,
    required WorkoutSession? lastWorkout,
    required String? suggestedNextWorkout,
    required List<Achievement> recentAchievements,
  }) = _HomeLoaded;
  const factory HomeState.error(String message) = _HomeError;
}
```

### 5.2 Active Workout State

```dart
@freezed
class ActiveWorkoutState with _$ActiveWorkoutState {
  const factory ActiveWorkoutState.initial() = _ActiveInitial;
  const factory ActiveWorkoutState.loading() = _ActiveLoading;
  const factory ActiveWorkoutState.active({
    required WorkoutSession session,
    required Duration timer,
    required bool isPaused,
    required int currentExerciseIndex,
    required List<ExerciseLogEntry> exerciseLogs,
  }) = _ActiveWorkout;
  const factory ActiveWorkoutState.finished({
    required WorkoutSession session,
    required int xpEarned,
    required List<Achievement> unlockedAchievements,
  }) = _ActiveFinished;
  const factory ActiveWorkoutState.cancelled() = _ActiveCancelled;
  const factory ActiveWorkoutState.error(String message) = _ActiveError;
}

@freezed
class ExerciseLogEntry with _$ExerciseLogEntry {
  const factory ExerciseLogEntry({
    required String exerciseId,
    required String exerciseName,
    required ExerciseStatus status,
    double? weightKg,
    int? reps,
    int? sets,
    String? notes,
  }) = _ExerciseLogEntryData;
}

enum ExerciseStatus {
  pending,
  inProgress,
  completed,
  skipped,
}
```

### 5.3 History State

```dart
@freezed
class HistoryState with _$HistoryState {
  const factory HistoryState.initial() = _HistoryInitial;
  const factory HistoryState.loading() = _HistoryLoading;
  const factory HistoryState.loaded({
    required HistoryPeriod period,
    required Map<DateTime, List<WorkoutSession>> groupedSessions,
    required MuscleGroup? filterGroup,
    required bool hasMore,
  }) = _HistoryLoaded;
  const factory HistoryState.error(String message) = _HistoryError;
}

enum HistoryPeriod { week, month, all }
```

### 5.4 Evolution State

```dart
@freezed
class EvolutionState with _$EvolutionState {
  const factory EvolutionState.initial() = _EvolutionInitial;
  const factory EvolutionState.loading() = _EvolutionLoading;
  const factory EvolutionState.loaded({
    required String exerciseId,
    required String exerciseName,
    required EvolutionPeriod period,
    required List<DataPoint> dataPoints,
    required ProgressionSummary summary,
  }) = _EvolutionLoaded;
  const factory EvolutionState.error(String message) = _EvolutionError;
}

@freezed
class DataPoint with _$DataPoint {
  const factory DataPoint({
    required DateTime date,
    required double weightKg,
    required int reps,
    required int sets,
    required double volumeKg,
  }) = _DataPointData;
}

@freezed
class ProgressionSummary with _$ProgressionSummary {
  const factory ProgressionSummary({
    required double startWeight,
    required double currentWeight,
    required double maxWeight,
    required double progressPercentage,
    required DateTime maxWeightDate,
    required int totalSessions,
  }) = _ProgressionSummaryData;
}

enum EvolutionPeriod { days30, days90, year1, all }
```

---

## 6. USE CASE SPECIFICATIONS

### 6.1 StartWorkoutSession

```dart
/// Creates a new workout session from a template.
///
/// Input: templateId (String)
/// Output: Either<Failure, WorkoutSession>
///
/// Steps:
/// 1. Fetch template from repository
/// 2. Create WorkoutSession from template data
/// 3. Set startedAt to DateTime.now()
/// 4. Initialize all exercises with pending status
/// 5. Save session to repository
/// 6. Return created session
///
/// Error conditions:
/// - Template not found
/// - Database write failure
class StartWorkoutSession {
  final WorkoutRepository _repository;

  StartWorkoutSession(this._repository);

  Future<Either<Failure, WorkoutSession>> execute(String templateId) async {
    try {
      final template = await _repository.getTemplate(templateId);
      final session = WorkoutSession.fromTemplate(template);
      await _repository.saveSession(session);
      return Right(session);
    } on NotFoundException {
      return const Left(ValidationFailure('Template not found'));
    } on DatabaseException catch (e) {
      return Left(DatabaseFailure(e.message));
    }
  }
}
```

### 6.2 UpdateStreak

```dart
/// Updates the user's workout streak.
///
/// Input: workoutDate (DateTime)
/// Output: Either<Failure, StreakUpdateResult>
///
/// Logic:
/// - If last workout was yesterday → increment streak
/// - If last workout was today → no change (already counted)
/// - If last workout was > 1 day ago → reset streak to 1
/// - Update longest_streak if current exceeds it
///
/// Error conditions:
/// - User not found
/// - Database write failure
class UpdateStreak {
  final GamificationRepository _repository;

  UpdateStreak(this._repository);

  Future<Either<Failure, StreakUpdateResult>> execute(
    DateTime workoutDate,
  ) async {
    try {
      final streak = await _repository.getStreak();
      final today = DateTime.now().dateOnly;
      final workoutDay = workoutDate.dateOnly;
      final yesterday = today.subtract(const Duration(days: 1));

      int newCurrentStreak;
      int newLongestStreak = streak.longestStreak;

      if (workoutDay == today) {
        // Already worked out today, no change
        return const Right(StreakUpdateResult.noChange);
      }

      if (workoutDay == yesterday || streak.lastWorkoutDate == null) {
        // Consecutive day or first workout
        newCurrentStreak = streak.currentStreak + 1;
      } else {
        // Gap detected, reset
        newCurrentStreak = 1;
      }

      if (newCurrentStreak > newLongestStreak) {
        newLongestStreak = newCurrentStreak;
      }

      await _repository.updateStreak(
        currentStreak: newCurrentStreak,
        longestStreak: newLongestStreak,
        lastWorkoutDate: workoutDay,
      );

      return Right(StreakUpdateResult.updated(
        newCurrentStreak,
        newLongestStreak,
      ));
    } on DatabaseException catch (e) {
      return Left(DatabaseFailure(e.message));
    }
  }
}
```

### 6.3 CheckAchievements

```dart
/// Evaluates all achievement conditions after a workout.
///
/// Input: WorkoutSession
/// Output: Either<Failure, List<Achievement>> (newly unlocked)
///
/// Achievements evaluated:
/// - first_step: session count == 1
/// - perfect_week: streak >= 7
/// - century: session count >= 100
/// - one_ton: total volume >= 1000
/// - iron_supina: bench press >= 100kg
/// - consistent: 4x/week for 1 month
/// - early_bird: workout started before 7am
/// - night_owl: workout started after 9pm
/// - marathon: duration >= 90 min
/// - weekend_warrior: workout on Sat and Sun
class CheckAchievements {
  final GamificationRepository _repository;

  CheckAchievements(this._repository);

  Future<Either<Failure, List<Achievement>>> execute(
    WorkoutSession session,
  ) async {
    try {
      final unlocked = <Achievement>[];
      final alreadyUnlocked = await _repository.getUnlockedAchievements();
      final stats = await _repository.getUserStats();

      // Evaluate each achievement
      if (!alreadyUnlocked.contains('first_step') && stats.totalWorkouts == 1) {
        unlocked.add(await _unlock('first_step'));
      }

      if (!alreadyUnlocked.contains('perfect_week') && stats.currentStreak >= 7) {
        unlocked.add(await _unlock('perfect_week'));
      }

      if (!alreadyUnlocked.contains('century') && stats.totalWorkouts >= 100) {
        unlocked.add(await _unlock('century'));
      }

      if (!alreadyUnlocked.contains('one_ton') && session.totalVolumeKg >= 1000) {
        unlocked.add(await _unlock('one_ton'));
      }

      // ... evaluate all others

      return Right(unlocked);
    } on DatabaseException catch (e) {
      return Left(DatabaseFailure(e.message));
    }
  }

  Future<Achievement> _unlock(String code) async {
    final achievement = await _repository.getAchievementByCode(code);
    await _repository.unlockAchievement(achievement.id);
    return achievement;
  }
}
```

### 6.4 CalculateXP

```dart
/// Calculates and awards XP for completing a workout.
///
/// Input: WorkoutSession
/// Output: Either<Failure, int> (XP earned)
///
/// XP Formula:
/// - Base: 50 XP
/// - Duration bonus:
///   - > 30 min: +5 XP
///   - > 45 min: +10 XP
///   - > 60 min: +25 XP
/// - Streak bonus (on milestones):
///   - 7-day streak: +100 XP
///   - 30-day streak: +500 XP
/// - PR bonus: +50 XP per exercise PR
///
/// Level thresholds:
/// - Level 1-5: 100 XP per level
/// - Level 6-10: 200 XP per level
/// - Level 11-20: 350 XP per level
/// - Level 21-30: 500 XP per level
/// - Level 31+: 750 XP per level
class CalculateXP {
  final GamificationRepository _repository;

  CalculateXP(this._repository);

  Future<Either<Failure, int>> execute(WorkoutSession session) async {
    try {
      int totalXP = 50; // Base

      // Duration bonus
      if (session.durationMinutes != null) {
        if (session.durationMinutes! > 60) {
          totalXP += 25;
        } else if (session.durationMinutes! > 45) {
          totalXP += 10;
        } else if (session.durationMinutes! > 30) {
          totalXP += 5;
        }
      }

      // Streak bonus
      final streak = await _repository.getStreak();
      if (streak.currentStreak == 7) {
        totalXP += 100;
      } else if (streak.currentStreak == 30) {
        totalXP += 500;
      }

      // Save XP
      await _repository.addXP(totalXP);

      return Right(totalXP);
    } on DatabaseException catch (e) {
      return Left(DatabaseFailure(e.message));
    }
  }
}
```

---

## 7. UI COMPONENT SPECIFICATIONS

### 7.1 Design Tokens

```dart
// lib/core/theme/colors.dart
class IronColors {
  // Primary
  static const orange = Color(0xFFFF6B35);
  static const orangeLight = Color(0xFFFF8F5E);
  static const orangeDark = Color(0xFFE55A25);

  // Dark theme surfaces
  static const background = Color(0xFF121212);
  static const surface = Color(0xFF1E1E1E);
  static const surfaceElevated = Color(0xFF2A2A2A);
  static const surfaceCard = Color(0xFF252525);
  static const border = Color(0xFF333333);

  // Text
  static const textPrimary = Color(0xFFFAFAFA);
  static const textSecondary = Color(0xFFB3B3B3);
  static const textTertiary = Color(0xFF808080);
  static const textDisabled = Color(0xFF4D4D4D);

  // Status
  static const success = Color(0xFF4CAF50);
  static const warning = Color(0xFFFFC107);
  static const error = Color(0xFFF44336);
  static const info = Color(0xFF2196F3);

  // Muscle group colors
  static const chest = Color(0xFFFF6B35);
  static const back = Color(0xFF2196F3);
  static const legs = Color(0xFF4CAF50);
  static const shoulders = Color(0xFF9C27B0);
  static const biceps = Color(0xFFE91E63);
  static const triceps = Color(0xFFFF9800);
  static const core = Color(0xFF607D8B);
  static const cardio = Color(0xFFF44336);
}
```

### 7.2 Spacing Scale

```dart
// lib/core/theme/spacing.dart
class IronSpacing {
  static const double xs = 4.0;
  static const double sm = 8.0;
  static const double md = 16.0;
  static const double lg = 24.0;
  static const double xl = 32.0;
  static const double xxl = 48.0;
  static const double xxxl = 64.0;
}
```

### 7.3 Typography Scale

```dart
// lib/core/theme/typography.dart
class IronTypography {
  static const display = TextStyle(
    fontSize: 32,
    fontWeight: FontWeight.bold,
    height: 1.2,
    letterSpacing: -0.5,
  );

  static const h1 = TextStyle(
    fontSize: 28,
    fontWeight: FontWeight.w600,
    height: 1.2,
  );

  static const h2 = TextStyle(
    fontSize: 22,
    fontWeight: FontWeight.w600,
    height: 1.3,
  );

  static const h3 = TextStyle(
    fontSize: 18,
    fontWeight: FontWeight.w500,
    height: 1.3,
  );

  static const body = TextStyle(
    fontSize: 16,
    fontWeight: FontWeight.w400,
    height: 1.5,
  );

  static const bodySmall = TextStyle(
    fontSize: 14,
    fontWeight: FontWeight.w400,
    height: 1.5,
  );

  static const caption = TextStyle(
    fontSize: 12,
    fontWeight: FontWeight.w500,
    height: 1.4,
  );

  static const button = TextStyle(
    fontSize: 16,
    fontWeight: FontWeight.w600,
    height: 1.2,
  );
}
```

### 7.4 Reusable Component Specifications

#### IronlogButton

```dart
/// Primary action button.
///
/// Variants:
/// - primary: Orange background, white text (CTAs)
/// - secondary: Transparent, orange border, orange text
/// - ghost: Transparent, orange text, no border
/// - danger: Red background, white text
///
/// States:
/// - enabled: Full opacity
/// - disabled: 50% opacity, no interaction
/// - loading: Spinner replaces text
///
/// Sizes:
/// - large: Height 56, padding 16 horizontal
/// - medium: Height 48, padding 16 horizontal (default)
/// - small: Height 40, padding 12 horizontal
class IronlogButton extends StatelessWidget {
  const IronlogButton({
    required this.onPressed,
    required this.text,
    this.variant = ButtonVariant.primary,
    this.size = ButtonSize.medium,
    this.isLoading = false,
    this.icon,
    this.fullWidth = false,
    super.key,
  });

  final VoidCallback? onPressed;
  final String text;
  final ButtonVariant variant;
  final ButtonSize size;
  final bool isLoading;
  final IconData? icon;
  final bool fullWidth;
}
```

#### StreakDisplay

```dart
/// Shows current streak with fire emoji.
///
/// Display format: "🔥 7 dias"
///
/// Sizes:
/// - compact: "🔥 7"
/// - normal: "🔥 7 dias"
/// - expanded: "🔥 7 dias seguidos!"
///
/// Colors:
/// - 1-6 days: Orange
/// - 7-13 days: Orange + glow
/// - 14-29 days: Gold
/// - 30+ days: Gold + rainbow glow
class StreakDisplay extends StatelessWidget {
  const StreakDisplay({
    required this.streak,
    this.size = StreakSize.normal,
    super.key,
  });

  final int streak;
  final StreakSize size;
}
```

#### LevelBadge

```dart
/// Displays user level with circular progress.
///
/// Layout:
/// ┌─────────┐
/// │    12   │  ← Level number (center)
/// │  ╱──╲   │  ← Circular progress (XP to next)
/// └─────────┘
/// Guerreiro  ← Title (below, optional)
///
/// Sizes:
/// - small: 32px diameter (list items)
/// - medium: 48px diameter (header)
/// - large: 80px diameter (profile)
class LevelBadge extends StatelessWidget {
  const LevelBadge({
    required this.level,
    required this.xp,
    required this.xpToNext,
    required this.title,
    this.size = LevelBadgeSize.medium,
    this.showTitle = false,
    super.key,
  });

  final int level;
  final int xp;
  final int xpToNext;
  final String title;
  final LevelBadgeSize size;
  final bool showTitle;
}
```

---

## 8. AD INTEGRATION SPECIFICATIONS

### 8.1 AdMob Configuration

```dart
// lib/core/services/ad_service.dart
class AdService {
  // Test IDs (development)
  static const bannerAdUnitId = 'ca-app-pub-3940256099942544/6300978111';
  static const interstitialAdUnitId = 'ca-app-pub-3940256099942544/1033173712';

  // Production IDs (replace before release)
  static const productionBannerAdUnitId = 'ca-app-pub-XXXX/YYYY';
  static const productionInterstitialAdUnitId = 'ca-app-pub-XXXX/YYYY';

  static bool get isTesting => kDebugMode;

  String get bannerAdUnitId =>
      isTesting ? AdService.bannerAdUnitId : AdService.productionBannerAdUnitId;

  String get interstitialAdUnitId =>
      isTesting ? AdService.interstitialAdUnitId : AdService.productionInterstitialAdUnitId;
}
```

### 8.2 Banner Ad Specification

```dart
// Placement: Bottom of Home, Workout Templates, History screens
// Size: AdaptiveBanner (fits screen width)
// Refresh: Auto-refresh every 60 seconds
// Behavior:
//   - Show loading indicator while loading
//   - Hide if failed to load (don't show empty space)
//   - Never show on Active Workout screen
//   - Never show on Premium user screens

class AdBannerWidget extends ConsumerStatefulWidget {
  const AdBannerWidget({super.key});

  @override
  ConsumerState<AdBannerWidget> createState() => _AdBannerWidgetState();
}

class _AdBannerWidgetState extends ConsumerState<AdBannerWidget> {
  BannerAd? _bannerAd;
  bool _isLoaded = false;

  @override
  void initState() {
    super.initState();
    _loadAd();
  }

  void _loadAd() {
    if (!ref.watch(showAdsProvider)) return; // Premium check

    _bannerAd = BannerAd(
      adUnitId: ref.watch(adServiceProvider).bannerAdUnitId,
      size: AdSize.fullBanner,
      request: const AdRequest(),
      listener: BannerAdListener(
        onAdLoaded: (_) => setState(() => _isLoaded = true),
        onAdFailedToLoad: (_, __) => setState(() => _isLoaded = false),
      ),
    )..load();
  }

  @override
  Widget build(BuildContext context) {
    if (!_isLoaded || !ref.watch(showAdsProvider)) {
      return const SizedBox.shrink();
    }
    return SizedBox(
      width: _bannerAd!.size.width.toDouble(),
      height: _bannerAd!.size.height.toDouble(),
      child: AdWidget(ad: _bannerAd!),
    );
  }
}
```

### 8.3 Interstitial Ad Specification

```dart
// Trigger: After finishing a workout
// Frequency: Every 2nd workout completion
// Behavior:
//   - Preload on app start
//   - Show after workout summary (2 second delay)
//   - If not loaded, skip silently
//   - Track impression and completion events

class WorkoutInterstitialManager {
  InterstitialAd? _interstitialAd;
  int _workoutCount = 0;
  bool _isPreloaded = false;

  void preload() {
    InterstitialAd.load(
      adUnitId: _adService.interstitialAdUnitId,
      request: const AdRequest(),
      adLoadCallback: InterstitialAdLoadCallback(
        onAdLoaded: (ad) {
          _interstitialAd = ad;
          _isPreloaded = true;
        },
        onAdFailedToLoad: (error) {
          _isPreloaded = false;
        },
      ),
    );
  }

  void showIfDue(VoidCallback onComplete) {
    _workoutCount++;

    if (_workoutCount % 2 != 0) {
      // Only show on even workouts
      onComplete();
      return;
    }

    if (_interstitialAd != null && _isPreloaded) {
      _interstitialAd!.fullScreenContentCallback = FullScreenContentCallback(
        onAdDismissedFullScreenContent: (ad) {
          ad.dispose();
          _isPreloaded = false;
          preload(); // Preload next
          onComplete();
        },
        onAdFailedToShowFullScreenContent: (ad, error) {
          ad.dispose();
          _isPreloaded = false;
          onComplete();
        },
      );
      _interstitialAd!.show();
    } else {
      onComplete();
    }
  }
}
```

---

## 9. NOTIFICATION SPECIFICATIONS

### 9.1 Local Notification Types

```dart
// lib/core/services/notification_service.dart

enum NotificationType {
  workoutReminder,
  streakWarning,
  streakBroken,
  weeklySummary,
}

class NotificationSpec {
  final String id;
  final String title;
  final String body;
  final NotificationType type;
  final Duration? scheduledDelay;
  final Map<String, dynamic>? payload;

  static NotificationSpec workoutReminder({Time scheduledTime}) => NotificationSpec(
    id: 'workout_reminder',
    title: '💪 Hora do treino!',
    body: 'Não perca seu streak! Registre seu treino agora.',
    type: NotificationType.workoutReminder,
    scheduledDelay: scheduledTime,
  );

  static NotificationSpec streakWarning() => NotificationSpec(
    id: 'streak_warning',
    title: '🔥 Streak em risco!',
    body: 'Você está prestes a perder seu streak. Treine hoje!',
    type: NotificationType.streakWarning,
  );

  static NotificationSpec streakBroken() => NotificationSpec(
    id: 'streak_broken',
    title: '😔 Streak perdido',
    body: 'Seu streak foi resetado. Comece um novo hoje!',
    type: NotificationType.streakBroken,
  );
}
```

---

## 10. ERROR HANDLING SPECIFICATIONS

### 10.1 Exception Classes

```dart
// lib/core/errors/exceptions.dart
class DatabaseException implements Exception {
  final String message;
  final Object? originalError;
  const DatabaseException(this.message, [this.originalError]);
}

class ValidationException implements Exception {
  final String message;
  final Map<String, String>? fieldErrors;
  const ValidationException(this.message, [this.fieldErrors]);
}

class NotFoundException implements Exception {
  final String resource;
  final String id;
  const NotFoundException(this.resource, this.id);
}

class SyncException implements Exception {
  final String message;
  final String entityType;
  final String entityId;
  const SyncException(this.message, this.entityType, this.entityId);
}

class PremiumRequiredException implements Exception {
  final String feature;
  const PremiumRequiredException(this.feature);
}
```

### 10.2 Failure Classes

```dart
// lib/core/errors/failures.dart
sealed class Failure {
  final String message;
  const Failure(this.message);
}

class DatabaseFailure extends Failure {
  final Object? originalError;
  const DatabaseFailure(super.message, [this.originalError]);
}

class ValidationFailure extends Failure {
  final Map<String, String>? fieldErrors;
  const ValidationFailure(super.message, [this.fieldErrors]);
}

class NotFoundFailure extends Failure {
  final String resource;
  const NotFoundFailure(this.resource) : super('$resource not found');
}

class SyncFailure extends Failure {
  const SyncFailure(super.message);
}

class PremiumRequiredFailure extends Failure {
  final String feature;
  const PremiumRequiredFailure(this.feature) : super('Premium required: $feature');
}

class NetworkFailure extends Failure {
  const NetworkFailure(super.message);
}
```

### 10.3 Error Mapping (Global)

```dart
// lib/shared/router/error_routes.dart
// Centralized error page routing

class ErrorRouter {
  static Widget handleError(BuildContext context, Failure failure) {
    return ErrorPage(
      title: _getErrorTitle(failure),
      message: failure.message,
      actionLabel: _getActionLabel(failure),
      onAction: () => _handleAction(context, failure),
    );
  }

  static String _getErrorTitle(Failure failure) {
    return switch (failure) {
      DatabaseFailure() => 'Erro de banco de dados',
      ValidationFailure() => 'Erro de validação',
      NotFoundFailure() => 'Não encontrado',
      SyncFailure() => 'Erro de sincronização',
      PremiumRequiredFailure() => 'Requer Premium',
      NetworkFailure() => 'Sem conexão',
    };
  }
}
```

---

## 11. PERFORMANCE SPECIFICATIONS

### 11.1 Target Benchmarks

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Cold start | < 2s | `flutter run --profile --trace-startup` |
| First frame | < 500ms | DevTools Performance |
| Jank-free scrolling | < 1% dropped frames | DevTools Performance |
| DB query (history 20 items) | < 100ms | Stopwatch in DAO |
| Chart render (90 days) | < 500ms | Stopwatch |
| APK size | < 25MB | `flutter build apk --analyze-size` |
| Memory (idle) | < 80MB | DevTools Memory |
| Memory (active workout) | < 150MB | DevTools Memory |

### 11.2 Performance Checklist

```
Build:
[ ] Release mode: flutter build apk --release
[ ] Tree shake: Enabled by default
[ ] Minify: Enabled in release
[ ] Split per ABI: Enabled
[ ] Analyze size: flutter build apk --analyze-size

Runtime:
[ ] No setState in build methods
[ ] const constructors where possible
[ ] ListView.builder for lists
[ ] Debounced search inputs
[ ] Lazy-loaded images (CachedNetworkImage)
[ ] Avoid rebuilds with Selector/Ref.watch scoping

Database:
[ ] All queries indexed
[ ] No N+1 queries
[ ] Batch operations for inserts
[ ] Transactions for multi-table writes
```

---

## 12. TESTING SPECIFICATIONS

### 12.1 Test File Organization

```
test/
├── unit/
│   ├── domain/
│   │   └── usecases/
│   │       ├── finish_workout_session_test.dart
│   │       ├── update_streak_test.dart
│   │       ├── check_achievements_test.dart
│   │       └── calculate_xp_test.dart
│   └── data/
│       └── repositories/
│           ├── workout_repository_impl_test.dart
│           └── exercise_repository_impl_test.dart
│
├── widget/
│   ├── screens/
│   │   ├── home_screen_test.dart
│   │   ├── active_workout_screen_test.dart
│   │   └── history_screen_test.dart
│   └── components/
│       ├── exercise_card_test.dart
│       ├── streak_display_test.dart
│       └── level_badge_test.dart
│
└── helpers/
    ├── test_fixtures.dart
    └── mock_providers.dart
```

### 12.2 Test Fixture Pattern

```dart
// test/helpers/test_fixtures.dart
class WorkoutFixtures {
  static WorkoutTemplate get template {
    return WorkoutTemplate(
      id: 'tpl-test',
      name: 'Test Workout',
      exercises: [
        WorkoutTemplateExercise(
          id: 'wte-1',
          exerciseId: 'ex_bench_barbell',
          orderIndex: 0,
          defaultWeight: 50,
          defaultReps: 12,
          defaultSets: 4,
        ),
      ],
    );
  }

  static WorkoutSession get session {
    return WorkoutSession(
      id: 'ws-test',
      templateId: 'tpl-test',
      name: 'Test Workout',
      startedAt: DateTime.now().subtract(const Duration(minutes: 42)),
      finishedAt: DateTime.now(),
      durationMinutes: 42,
      totalVolumeKg: 2840,
      exercises: [],
    );
  }
}
```

### 12.3 Coverage Requirements

| Layer | Minimum Coverage |
|-------|-----------------|
| Domain (Use Cases) | 90% |
| Data (Repositories) | 80% |
| Presentation (ViewModels) | 60% |
| Presentation (Widgets) | 50% |
| Overall | 70% |

---

## 13. DEPLOYMENT SPECIFICATIONS

### 13.1 Version Management

```yaml
# pubspec.yaml
version: 1.0.0+1
#            │   │ │
#            │   │ └─ Build number (increment each upload)
#            │   └── Patch version
#            └───── Major.Minor
```

### 13.2 Build Commands

```bash
# Development
flutter run
flutter run --profile

# Android Release
flutter build appbundle --release
# Output: build/app/outputs/bundle/release/app-release.aab

# iOS Release
flutter build ipa --release
# Output: build/ios/ipa/*.ipa

# Analyze APK size
flutter build apk --analyze-size
```

### 13.3 Play Store Requirements

```
Required Assets:
├── App icon (512×512 PNG)
├── Feature graphic (1024×500 PNG)
├── Screenshots (min 2):
│   ├── Phone (16:9 or 9:16): 1080×1920 or 1920×1080
│   └── 7-inch tablet (16:9): 1080×1920
├── Short description (80 chars)
├── Full description (4000 chars)
├── Privacy policy URL
└── Contact email
```

### 13.4 App Store Requirements

```
Required Assets:
├── App icon (1024×1024 PNG)
├── Screenshots (min 2):
│   ├── iPhone 6.7" (1290×2796)
│   └── iPhone 6.5" (1242×2688)
├── Preview video (optional)
├── Description (4000 chars)
├── Keywords (100 chars)
├── Privacy policy URL
└── Support URL
```

---

## 14. CODING STANDARDS

### 14.1 Naming Conventions

```dart
// Files: snake_case
workout_repository_impl.dart
active_workout_screen.dart

// Classes: PascalCase
class WorkoutRepository {}
class ActiveWorkoutScreen extends StatelessWidget {}

// Variables/Functions: camelCase
final workoutSession = ...;
void finishWorkout() {}

// Constants: camelCase (not UPPER_CASE)
const maxExercisesPerWorkout = 30;

// Enums: PascalCase + camelCase values
enum WorkoutStatus { pending, active, finished, cancelled }

// Providers: camelCase + "Provider" suffix
final workoutRepositoryProvider = Provider<WorkoutRepository>(...);

// Private: leading underscore
class _WorkoutState extends State<WorkoutScreen> {}
```

### 14.2 File Organization

```dart
// 1. Imports (sorted)
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

// 2. Part directives (generated files)
part 'workout_state.freezed.dart';

// 3. Constants (file-level)
const _maxExercises = 30;

// 4. Classes
class WorkoutScreen extends ConsumerWidget { ... }

// 5. Enums
enum WorkoutStatus { ... }

// 6. Extensions (at bottom)
extension WorkoutExtension on WorkoutSession { ... }
```

### 14.3 Import Order

```dart
// 1. Dart SDK
import 'dart:async';
import 'dart:io';

// 2. Flutter SDK
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

// 3. External packages (alphabetical)
import 'package:dartz/dartz.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

// 4. Internal imports (alphabetical, relative)
import '../domain/entities/workout_session.dart';
import '../domain/repositories/workout_repository.dart';
import '../domain/usecases/finish_workout_session.dart';
```

---

**END OF TECHNICAL SPECIFICATIONS**
