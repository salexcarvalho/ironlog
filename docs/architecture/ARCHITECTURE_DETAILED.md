# 🏗️ ARCHITECTURE DOCUMENT — IRONLOG

> **Version:** 4.0 (Phase 1-5 + Hardening + Dashboard S1-S11 + **Branding/White-Label IMPLEMENTED**)
> **Date:** 2026-04-12
> **Status:** ✅ Fases 1-5 completas | ✅ Hardening API P0-P2 | ✅ Dashboard & Compliance implementado | ✅ Branding/White-Label/Gamificação implementados | 🚧 Go-live
> **Audience:** Engineering Team

[📊 Ver STATUS.md para progresso completo](../product/STATUS.md)
[🎨 Ver BRANDING_ARCHITECTURE.md para identidade visual](BRANDING_ARCHITECTURE.md)
[🏢 Ver APP_WHITE_LABEL_PLAN.md para multi-tenant app](../plans/APP_WHITE_LABEL_PLAN.md)
[📊 Ver DASHBOARD_RESTRUCTURE_PLAN.md para reestruturação do dashboard](../plans/DASHBOARD_RESTRUCTURE_PLAN.md)

---

## 1. ARCHITECTURE OVERVIEW

### 1.1 Architectural Style

**Clean Architecture** with **Feature-Based Modularization** and **Offline-First** data strategy.

```
┌──────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                         │
│  Flutter Widgets → Screens → ViewModels (Riverpod)           │
│  ──────────────────────────────────────────────────────────  │
│  Responsibility: UI rendering, user interaction, state display│
│  Dependencies: Points DOWN to Domain                         │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                      DOMAIN LAYER                            │
│  Entities → Use Cases → Repository Interfaces                │
│  ──────────────────────────────────────────────────────────  │
│  Responsibility: Business logic, rules, validation           │
│  Dependencies: NONE (pure Dart)                              │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                       DATA LAYER                             │
│  Repository Implementations → Data Sources → Models           │
│  ──────────────────────────────────────────────────────────  │
│  Responsibility: Data access, caching, sync, persistence     │
│  Dependencies: Points UP to Domain, DOWN to Infrastructure   │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                   INFRASTRUCTURE LAYER                       │
│  SQLite (Drift) → AdMob → RevenueCat → SharedPreferences    │
│  ──────────────────────────────────────────────────────────  │
│  Responsibility: External systems, SDKs, platform APIs       │
└──────────────────────────────────────────────────────────────┘
```

### 1.2 Dependency Rule

**Source code dependencies must always point inward.**

```
Presentation → Domain ← Data → Infrastructure

NEVER:
  Domain → Presentation  ❌
  Domain → Data          ❌
  Domain → Infrastructure ❌
```

### 1.3 Core Principles

| Principle | Application |
|-----------|-------------|
| **Single Responsibility** | Each class has one reason to change |
| **Dependency Inversion** | Depend on abstractions, not concretions |
| **Interface Segregation** | Small, focused repository interfaces |
| **Offline-First** | Local DB is primary source of truth |
| **Immutability** | All domain entities and states are immutable |
| **Testability** | Every layer testable in isolation |

### 1.4 Multi-Product Architecture (Implemented Baseline)

IronLog evolui para arquitetura multi-produto com três superfícies principais:

1. **App Mobile (Flutter)**: foco em treino, rotina e engajamento.
2. **API Platform (FastAPI)**: domínio, autenticação, gestão, social e compliance.
3. **Dashboard Web (`dashboard/`)**: operação de academia/profissional e governança.

```text
Mobile App (Flutter) ----\
                           ---> API Platform (Auth + Domain + Management + Privacy)
Dashboard Web (React) ----/
                                |
                                +--> Tenant Data (gym scoped)
                                +--> Audit & Compliance Services
```

---

## 2. MODULE STRUCTURE

### 2.1 Feature Modules

```
lib/
├── core/                    ← Shared across all features
│   ├── constants/           ← App constants, exercise library
│   ├── theme/               ← Design system (colors, typography, spacing)
│   ├── utils/               ← Pure utility functions
│   ├── services/            ← Cross-cutting services (ads, analytics, notifications)
│   ├── widgets/             ← Reusable UI components
│   ├── errors/              ← Exception and failure classes
│   └── types/               ← Type aliases and typedefs
│
├── features/                ← Feature modules (independent)
│   ├── home/                ← Home dashboard
│   ├── workouts/            ← Workout management + active logging
│   ├── history/             ← Workout history and filtering
│   ├── evolution/           ← Progress charts and analytics
│   ├── gamification/        ← Streaks, XP, levels, achievements
│   ├── profile/             ← User profile and settings
│   └── premium/             ← Premium paywall and IAP
│
└── shared/                  ← Shared infrastructure
    ├── database/            ← Drift database definition
    ├── router/              ← GoRouter configuration
    └── di/                  ← Riverpod providers (DI container)
```

### 2.2 Feature Module Internal Structure

Each feature follows this pattern:

```
features/<feature>/
├── data/
│   ├── datasources/         ← Local/remote data access
│   │   └── <feature>_local_datasource.dart
│   ├── models/              ← Serializable data classes (JSON/DB)
│   │   └── <entity>_model.dart
│   └── repositories/        ← Repository implementations
│       └── <feature>_repository_impl.dart
│
├── domain/
│   ├── entities/            ← Pure business objects
│   │   └── <entity>.dart
│   ├── repositories/        ← Repository interfaces (abstract)
│   │   └── <feature>_repository.dart
│   └── usecases/            ← Business logic operations
│       ├── <action>_<entity>.dart
│       └── ...
│
└── presentation/
    ├── screens/             ← Full-screen widgets
    │   └── <feature>_screen.dart
    ├── widgets/             ← Feature-specific widgets
    │   └── <component>.dart
    └── viewmodels/          ← Riverpod StateNotifiers
        └── <feature>_viewmodel.dart
```

---

## 3. LAYER RESPONSIBILITIES

### 3.1 Domain Layer (Pure Dart)

```dart
// ENTITY — Pure business object, no dependencies
class WorkoutSession {
  final String id;
  final String templateId;
  final String name;
  final DateTime startedAt;
  final DateTime? finishedAt;
  final int? durationMinutes;
  final double totalVolumeKg;
  final List<WorkoutSessionExercise> exercises;
  final String? notes;

  const WorkoutSession({
    required this.id,
    required this.templateId,
    required this.name,
    required this.startedAt,
    this.finishedAt,
    this.durationMinutes,
    this.totalVolumeKg = 0,
    this.exercises = const [],
    this.notes,
  });
}

// REPOSITORY INTERFACE — Abstract contract
abstract class WorkoutRepository {
  Future<List<WorkoutTemplate>> getTemplates();
  Future<WorkoutTemplate> getTemplate(String id);
  Future<void> saveTemplate(WorkoutTemplate template);
  Future<void> deleteTemplate(String id);
  Future<List<WorkoutSession>> getHistory({DateTime? from, DateTime? to});
  Future<WorkoutSession> startSession(WorkoutSession session);
  Future<WorkoutSession> finishSession(String id);
}

// USE CASE — Single business operation
class FinishWorkoutSession {
  final WorkoutRepository _repository;
  final UpdateStreak _updateStreak;
  final CheckAchievements _checkAchievements;
  final CalculateXP _calculateXP;

  FinishWorkoutSession(
    this._repository,
    this._updateStreak,
    this._checkAchievements,
    this._calculateXP,
  );

  Future<Either<Failure, WorkoutResult>> execute(String sessionId) async {
    try {
      // 1. Finish the session (calculate duration, volume)
      final session = await _repository.finishSession(sessionId);

      // 2. Update streak
      await _updateStreak.execute(session.finishedAt!);

      // 3. Calculate and award XP
      final xp = await _calculateXP.execute(session);

      // 4. Check for new achievements
      final achievements = await _checkAchievements.execute(session);

      return Right(WorkoutResult(session, xp, achievements));
    } on Exception catch (e) {
      return Left(DatabaseFailure(e.toString()));
    }
  }
}
```

### 3.2 Data Layer

```dart
// MODEL — Serializable, extends entity
class WorkoutSessionModel extends WorkoutSession {
  const WorkoutSessionModel({
    required super.id,
    required super.templateId,
    required super.name,
    required super.startedAt,
    super.finishedAt,
    super.durationMinutes,
    super.totalVolumeKg,
    super.exercises,
    super.notes,
  });

  Map<String, dynamic> toJson() => {
    'id': id,
    'template_id': templateId,
    'name': name,
    'started_at': startedAt.toIso8601String(),
    'finished_at': finishedAt?.toIso8601String(),
    'duration_minutes': durationMinutes,
    'total_volume_kg': totalVolumeKg,
    'notes': notes,
  };

  factory WorkoutSessionModel.fromJson(Map<String, dynamic> json) =>
      WorkoutSessionModel(
        id: json['id'] as String,
        templateId: json['template_id'] as String,
        name: json['name'] as String,
        startedAt: DateTime.parse(json['started_at'] as String),
        finishedAt: json['finished_at'] != null
            ? DateTime.parse(json['finished_at'] as String)
            : null,
        durationMinutes: json['duration_minutes'] as int?,
        totalVolumeKg: (json['total_volume_kg'] as num).toDouble(),
        notes: json['notes'] as String?,
      );

  WorkoutSessionModel copyWith({
    String? id,
    String? templateId,
    String? name,
    DateTime? startedAt,
    DateTime? finishedAt,
    int? durationMinutes,
    double? totalVolumeKg,
    List<WorkoutSessionExercise>? exercises,
    String? notes,
  }) {
    return WorkoutSessionModel(
      id: id ?? this.id,
      templateId: templateId ?? this.templateId,
      name: name ?? this.name,
      startedAt: startedAt ?? this.startedAt,
      finishedAt: finishedAt ?? this.finishedAt,
      durationMinutes: durationMinutes ?? this.durationMinutes,
      totalVolumeKg: totalVolumeKg ?? this.totalVolumeKg,
      exercises: exercises ?? this.exercises,
      notes: notes ?? this.notes,
    );
  }
}

// LOCAL DATA SOURCE — Direct DB access
class WorkoutLocalDataSource {
  final AppDatabase _database;

  WorkoutLocalDataSource(this._database);

  Future<List<WorkoutSessionModel>> getHistory({
    DateTime? from,
    DateTime? to,
  }) async {
    final query = _database.select(_database.workoutSessions)
      ..where((t) => t.startedAt.isBiggerOrEqualValue(from ?? DateTime(2000)))
      ..orderBy([(t) => OrderingTerm.desc(t.startedAt)]);

    if (to != null) {
      // Additional filtering
    }

    final rows = await query.get();
    return rows.map(_sessionFromRow).toList();
  }

  Future<void> insertSession(WorkoutSessionModel session) async {
    await _database.into(_database.workoutSessions).insert(
      _sessionToCompanion(session),
    );
  }

  // ... other CRUD operations
}

// REPOSITORY IMPLEMENTATION — Orchestrates data sources
class WorkoutRepositoryImpl implements WorkoutRepository {
  final WorkoutLocalDataSource _localDataSource;
  final WorkoutRemoteDataSource? _remoteDataSource; // null until Phase 3

  WorkoutRepositoryImpl(
    this._localDataSource, [
    this._remoteDataSource,
  ]);

  @override
  Future<List<WorkoutSession>> getHistory({
    DateTime? from,
    DateTime? to,
  }) async {
    // Offline-first: read from local DB
    final sessions = await _localDataSource.getHistory(from: from, to: to);

    // Future: if remote available, merge and sync
    if (_remoteDataSource != null) {
      // await _syncRemoteSessions();
    }

    return sessions;
  }

  @override
  Future<WorkoutSession> finishSession(String id) async {
    final session = await _localDataSource.getSession(id);
    final finished = session.copyWith(
      finishedAt: DateTime.now(),
      durationMinutes: DateTime.now().difference(session.startedAt).inMinutes,
    );
    await _localDataSource.updateSession(finished);
    return finished;
  }

  // ... other implementations
}
```

### 3.3 Presentation Layer

```dart
// STATE — Immutable, uses Freezed
@freezed
class ActiveWorkoutState with _$ActiveWorkoutState {
  const factory ActiveWorkoutState.initial() = _Initial;
  const factory ActiveWorkoutState.active({
    required WorkoutSession session,
    required Duration timer,
    required int currentIndex,
  }) = _Active;
  const factory ActiveWorkoutState.finished({
    required WorkoutSession session,
    required int xpEarned,
    required List<Achievement> unlockedAchievements,
  }) = _Finished;
  const factory ActiveWorkoutState.error(String message) = _Error;
}

// VIEWMODEL — StateNotifier with Riverpod
class ActiveWorkoutViewModel extends StateNotifier<ActiveWorkoutState> {
  final StartWorkoutSession _startSession;
  final FinishWorkoutSession _finishSession;
  final Timer? _timer;

  ActiveWorkoutViewModel(
    this._startSession,
    this._finishSession,
  ) : super(const ActiveWorkoutState.initial());

  Future<void> startWorkout(String templateId) async {
    state = const ActiveWorkoutState.loading();
    final result = await _startSession.execute(templateId);
    result.fold(
      (failure) => state = ActiveWorkoutState.error(failure.message),
      (session) => state = ActiveWorkoutState.active(
        session: session,
        timer: Duration.zero,
        currentIndex: 0,
      ),
    );
  }

  void logExercise({
    required int exerciseIndex,
    required double weight,
    required int reps,
    required int sets,
  }) {
    if (state is! _Active) return;
    final currentState = state as _Active;
    // Update exercise data in state
    // ...
  }

  Future<void> finishWorkout() async {
    if (state is! _Active) return;
    final currentState = state as _Active;

    final result = await _finishSession.execute(currentState.session.id);
    result.fold(
      (failure) => state = ActiveWorkoutState.error(failure.message),
      (workoutResult) => state = ActiveWorkoutState.finished(
        session: workoutResult.session,
        xpEarned: workoutResult.xp,
        unlockedAchievements: workoutResult.achievements,
      ),
    );
  }

  void tickTimer() {
    if (state is! _Active) return;
    final currentState = state as _Active;
    state = currentState.copyWith(
      timer: currentState.timer + const Duration(seconds: 1),
    );
  }
}

// SCREEN — Consumes ViewModels via Riverpod
class ActiveWorkoutScreen extends ConsumerWidget {
  final String templateId;

  const ActiveWorkoutScreen({required this.templateId, super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(activeWorkoutViewModelProvider);

    return Scaffold(
      appBar: _buildAppBar(context, ref),
      body: state.when(
        initial: () => const Center(child: Text('Starting...')),
        loading: () => const Center(child: CircularProgressIndicator()),
        active: (session, timer, currentIndex) =>
            _buildActiveView(session, timer, currentIndex, ref),
        finished: (session, xp, achievements) =>
            _buildFinishedView(session, xp, achievements, ref),
        error: (message) => _buildErrorView(message, ref),
      ),
    );
  }
}
```

---

## 4. DATA FLOW PATTERNS

### 4.1 Workout Registration Flow

```
┌──────────┐     ┌──────────────┐     ┌───────────────┐
│  Screen  │────▶│  ViewModel   │────▶│   Use Case    │
│  (UI)    │     │ (State mgmt) │     │ (Business log)│
└──────────┘     └──────┬───────┘     └───────┬───────┘
       │                │                     │
       │                │               ┌─────▼──────┐
       │                │               │ Repository │
       │                │               │ Interface  │
       │                │               └─────┬──────┘
       │                │                     │
       │                │               ┌─────▼───────────┐
       │                │               │ Repository Impl │
       │                │               └─────┬───────────┘
       │                │                     │
       │                │               ┌─────▼──────────────┐
       │                │               │ Local Data Source  │
       │                │               │   (Drift/SQLite)   │
       │                │               └────────────────────┘
       │                │
       │         ┌──────▼──────┐
       │         │ State Update│
       │         │ (Immutable) │
       │         └──────┬──────┘
       │                │
  ┌────▼────┐     ┌─────▼─────┐
  │ Rebuild │◀────│ Riverpod  │
  │  UI     │     │  Notifies │
  └─────────┘     └───────────┘
```

### 4.2 Gamification Trigger Flow

```
finishWorkout()
    │
    ├─► Save session to DB
    │
    ├─► UpdateStreak.execute(date)
    │     ├─ Load current streak
    │     ├─ Calculate new streak value
    │     └─ Save updated streak
    │
    ├─► CalculateXP.execute(session)
    │     ├─ Base XP (50)
    │     ├─ Duration bonus (+10 if > 45min)
    │     ├─ Streak bonus (+100 if 7-day milestone)
    │     └─ Update user level
    │
    ├─► CheckAchievements.execute(session)
    │     ├─ Evaluate all achievement conditions
    │     ├─ Collect newly unlocked
    │     └─ Save to user_achievements
    │
    └─► Return WorkoutResult(session, xp, achievements)
          │
          └─► UI shows celebration
```

---

## 5. DATABASE ARCHITECTURE

### 5.1 Engine: Drift (SQLite ORM)

```dart
// Database definition
part 'app_database.g.dart';

@DriftDatabase(
  tables: [
    Users,
    MuscleGroups,
    Exercises,
    WorkoutTemplates,
    WorkoutTemplateExercises,
    WorkoutSessions,
    WorkoutSessionExercises,
    Achievements,
    UserAchievements,
    Streaks,
    UserLevels,
    SyncLog,
  ],
)
class AppDatabase extends _$AppDatabase {
  AppDatabase() : super(_openConnection());

  @override
  int get schemaVersion => 1;

  @override
  MigrationStrategy get migration => MigrationStrategy(
        onCreate: (Migrator m) => m.createAll(),
        onUpgrade: (Migrator m, int from, int to) async {
          // Future migrations
        },
      );

  // Seed default exercises on first run
  Future<void> seedExercises() async {
    final count = await countExerciseEntries();
    if (count == 0) {
      await batch((b) {
        for (final exercise in ExerciseLibrary.all) {
          b.insertInto(exerciseGroups, exercise.toInsertable());
        }
      });
    }
  }
}

LazyDatabase _openConnection() {
  return LazyDatabase(() async {
    final dbFolder = await getApplicationDocumentsDirectory();
    final file = File(p.join(dbFolder.path, 'ironlog.sqlite'));
    return NativeDatabase.createInBackground(file);
  });
}
```

### 5.2 DAO Pattern (via Drift)

Each table gets a typed DAO through Drift's code generation:

```dart
// Usage example
final sessions = await database.select(database.workoutSessions)
  ..where((t) => t.userId.equals(userId))
  ..orderBy([(t) => OrderingTerm.desc(t.startedAt)])
  ..limit(20);

// Insert with auto-generated UUID
await database.into(database.workoutSessions).insert(
  WorkoutSessionsCompanion.insert(
    id: Value(Uuid().v4()),
    userId: Value(userId),
    name: Value('Peito & Tríceps'),
    startedAt: Value(DateTime.now()),
  ),
);
```

---

## 6. STATE MANAGEMENT ARCHITECTURE

### 6.1 Riverpod Provider Hierarchy

```
ProviderScope (root)
  │
  ├─ Core Providers
  │   ├─ databaseProvider          → AppDatabase
  │   ├─ adServiceProvider         → AdService
  │   ├─ analyticsServiceProvider  → AnalyticsService
  │   └─ sharedPreferencesProvider → SharedPreferences
  │
  ├─ Data Layer Providers
  │   ├─ workoutLocalDataSourceProvider → WorkoutLocalDataSource
  │   ├─ exerciseLocalDataSourceProvider → ExerciseLocalDataSource
  │   └─ workoutRepositoryProvider → WorkoutRepository (impl)
  │
  ├─ Domain Layer Providers
  │   ├─ startWorkoutSessionProvider → StartWorkoutSession
  │   ├─ finishWorkoutSessionProvider → FinishWorkoutSession
  │   ├─ updateStreakProvider → UpdateStreak
  │   └─ checkAchievementsProvider → CheckAchievements
  │
  └─ Presentation Layer Providers
      ├─ homeViewModelProvider → StateNotifier<HomeState>
      ├─ activeWorkoutViewModelProvider → StateNotifier<ActiveWorkoutState>
      ├─ historyViewModelProvider → StateNotifier<HistoryState>
      └─ evolutionViewModelProvider → StateNotifier<EvolutionState>
```

### 6.2 State Lifecycle

```
App Start
  │
  ├─ Initialize database (lazy)
  ├─ Load user profile from DB
  ├─ Load streak and level
  ├─ Build HomeScreen
  │
  ├─ User navigates to Workouts
  │   ├─ ViewModel created (on first access)
  │   ├─ Load templates from DB
  │   └─ Display list
  │
  ├─ User starts workout
  │   ├─ ActiveWorkoutViewModel created
  │   ├─ Timer starts
  │   └─ State: Active
  │
  ├─ User finishes workout
  │   ├─ State: Finished
  │   ├─ Celebration shown
  │   └─ ViewModel disposed after navigation
  │
  └─ User exits app
      └─ All providers garbage collected
```

---

## 7. NAVIGATION ARCHITECTURE

### 7.1 GoRouter Configuration

```dart
final router = GoRouter(
  initialLocation: '/home',
  routes: [
    // Shell route for bottom navigation
  ShellRoute(
    builder: (context, state, child) => MainShell(child: child),
    routes: [
      GoRoute(
        path: '/home',
        builder: (context, state) => const HomeScreen(),
      ),
      GoRoute(
        path: '/workouts',
        builder: (context, state) => const WorkoutTemplatesScreen(),
        routes: [
          GoRoute(
            path: 'create',
            builder: (context, state) => const CreateWorkoutScreen(),
          ),
        ],
      ),
      GoRoute(
        path: '/history',
        builder: (context, state) => const HistoryScreen(),
        routes: [
          GoRoute(
            path: ':sessionId',
            builder: (context, state) =>
                WorkoutDetailScreen(sessionId: state.pathParameters['sessionId']!),
          ),
        ],
      ),
      GoRoute(
        path: '/evolution',
        builder: (context, state) => const EvolutionScreen(),
      ),
      GoRoute(
        path: '/profile',
        builder: (context, state) => const ProfileScreen(),
        routes: [
          GoRoute(
            path: 'achievements',
            builder: (context, state) => const AchievementsScreen(),
          ),
          GoRoute(
            path: 'premium',
            builder: (context, state) => const PremiumScreen(),
          ),
        ],
      ),
    ],
  ),

    // Full-screen routes (outside shell)
    GoRoute(
      path: '/workout/active/:sessionId',
      builder: (context, state) => ActiveWorkoutScreen(
        sessionId: state.pathParameters['sessionId']!,
      ),
    ),
    GoRoute(
      path: '/onboarding',
      builder: (context, state) => const OnboardingScreen(),
    ),
    GoRoute(
      path: '/exercise-library',
      builder: (context, state) => const ExerciseLibraryScreen(),
    ),
  ],
);
```

### 7.2 Navigation Guards

```dart
// Onboarding check
router.redirect = (context, state) {
  final hasSeenOnboarding = prefs.getBool('has_seen_onboarding') ?? false;

  if (!hasSeenOnboarding && state.uri.path != '/onboarding') {
    return '/onboarding';
  }
  return null; // no redirect
};
```

---

## 8. ERROR HANDLING ARCHITECTURE

### 8.1 Failure Hierarchy

```dart
// Domain layer failures
sealed class Failure {
  final String message;
  const Failure(this.message);
}

class DatabaseFailure extends Failure {
  const DatabaseFailure(super.message);
}

class ValidationFailure extends Failure {
  const ValidationFailure(super.message);
}

class SyncFailure extends Failure {
  const SyncFailure(super.message);
}

class NetworkFailure extends Failure {
  const NetworkFailure(super.message);
}

class PremiumRequiredFailure extends Failure {
  const PremiumRequiredFailure();
}
```

### 8.2 Error Handling Pattern

```dart
// Use Case level
class StartWorkoutSession {
  Future<Either<Failure, WorkoutSession>> execute(String templateId) async {
    try {
      final template = await _repository.getTemplate(templateId);
      final session = WorkoutSession.fromTemplate(template);
      await _repository.saveSession(session);
      return Right(session);
    } on DatabaseException catch (e) {
      return Left(DatabaseFailure(e.message));
    } on ValidationException catch (e) {
      return Left(ValidationFailure(e.message));
    } catch (e) {
      return Left(DatabaseFailure('Unexpected error: $e'));
    }
  }
}

// ViewModel level
Future<void> startWorkout(String templateId) async {
  state = const WorkoutState.loading();
  final result = await _startSession.execute(templateId);
  state = result.fold(
    (failure) => WorkoutState.error(failure.message),
    (session) => WorkoutState.active(session: session),
  );
}

// UI level
state.when(
  // ...
  error: (message) => ErrorView(
    message: message,
    onRetry: () => ref.read(activeWorkoutViewModelProvider.notifier)
        .startWorkout(templateId),
  ),
)
```

---

## 9. OFFLINE-FIRST ARCHITECTURE

### 9.1 Data Sync Strategy

```
┌─────────────────────────────────────────────┐
│              OFFLINE-FIRST                   │
│                                              │
│  Local DB (SQLite) = Source of Truth        │
│  │                                           │
│  ├─ All writes go to local DB first         │
│  ├─ All reads come from local DB            │
│  └─ Sync to cloud is opportunistic          │
│                                              │
│  Sync Log Table:                            │
│  ├─ entity_type (workout_session, streak)   │
│  ├─ entity_id (UUID)                        │
│  ├─ action (create, update, delete)         │
│  ├─ payload (JSON)                          │
│  ├─ is_synced (boolean)                     │
│  └─ created_at (timestamp)                  │
│                                              │
│  Sync Process (future):                     │
│  1. Check connectivity                      │
│  2. If online, fetch unsynced operations    │
│  3. Push to cloud API                       │
│  4. Mark as synced on success               │
│  5. Retry on failure (exponential backoff)  │
└─────────────────────────────────────────────┘
```

### 9.2 Connectivity Handler

```dart
class ConnectivityService {
  final Connectivity _connectivity = Connectivity();
  final StreamController<bool> _controller = StreamController<bool>.broadcast();

  Stream<bool> get connectivityStream => _controller.stream;

  ConnectivityService() {
    _connectivity.onConnectivityChanged.listen((result) {
      final isOnline = result != ConnectivityResult.none;
      _controller.add(isOnline);

      if (isOnline) {
        // Trigger sync
        syncService.syncPending();
      }
    });
  }
}
```

---

## 10. DEPENDENCY INJECTION

### 10.1 Riverpod as DI Container

```dart
// Core
final sharedPreferencesProvider = Provider<SharedPreferences>(...);
final databaseProvider = Provider<AppDatabase>(...);
final adServiceProvider = Provider<AdService>(...);
final analyticsServiceProvider = Provider<AnalyticsService>(...);

// Data Sources
final workoutLocalDataSourceProvider = Provider<WorkoutLocalDataSource>(
  (ref) => WorkoutLocalDataSource(ref.watch(databaseProvider)),
);

// Repositories
final workoutRepositoryProvider = Provider<WorkoutRepository>(
  (ref) => WorkoutRepositoryImpl(
    ref.watch(workoutLocalDataSourceProvider),
  ),
);

// Use Cases
final startWorkoutSessionProvider = Provider<StartWorkoutSession>(
  (ref) => StartWorkoutSession(
    ref.watch(workoutRepositoryProvider),
  ),
);

final finishWorkoutSessionProvider = Provider<FinishWorkoutSession>(
  (ref) => FinishWorkoutSession(
    ref.watch(workoutRepositoryProvider),
    ref.watch(updateStreakProvider),
    ref.watch(checkAchievementsProvider),
    ref.watch(calculateXPProvider),
  ),
);

// ViewModels
final activeWorkoutViewModelProvider = StateNotifierProvider<ActiveWorkoutViewModel, ActiveWorkoutState>(
  (ref) => ActiveWorkoutViewModel(
    ref.watch(startWorkoutSessionProvider),
    ref.watch(finishWorkoutSessionProvider),
  ),
);
```

### 10.2 Testing Overrides

```dart
// In tests
final container = ProviderContainer(
  overrides: [
    workoutRepositoryProvider.overrideWithValue(mockRepository),
    startWorkoutSessionProvider.overrideWithValue(mockStartSession),
    finishWorkoutSessionProvider.overrideWithValue(mockFinishSession),
  ],
);
```

---

## 11. SECURITY ARCHITECTURE

### 11.1 Data Protection

| Concern | Current Baseline | Dashboard & Compliance (Implemented + Go-live Track) |
|---------|------------------|------------------------------|
| Local DB | SQLite local para dados mobile | Endurecimento incremental para dados sensíveis |
| Sensitive data | Minimização e escopo funcional | Criptografia em repouso para artefatos críticos |
| API communication | HTTPS/TLS obrigatório | TLS 1.3 + políticas de rotação de segredo |
| Auth tokens | Fluxo mobile e API já ativo | Tokens com claims de tenant/permission + expiração curta |
| Privacy operations | Parcial no fluxo atual | LGPD operacional completo com auditoria e SLA |

### 11.2 Input Validation

```dart
// Domain-level validation
class WorkoutTemplateValidator {
  static Either<Failure, void> validateName(String name) {
    if (name.trim().isEmpty) {
      return const Left(ValidationFailure('Name cannot be empty'));
    }
    if (name.length > 100) {
      return const Left(ValidationFailure('Name cannot exceed 100 characters'));
    }
    return const Right(null);
  }

  static Either<Failure, void> validateExercises(List<Exercise> exercises) {
    if (exercises.isEmpty) {
      return const Left(ValidationFailure('At least one exercise is required'));
    }
    if (exercises.length > 30) {
      return const Left(ValidationFailure('Maximum 30 exercises per workout'));
    }
    return const Right(null);
  }
}
```

---

## 12. TESTING ARCHITECTURE

### 12.1 Test Pyramid

```
            ┌───────────┐
            │    E2E    │     5 tests
            ├───────────┤
           │   Widget   │    30 tests
           ├────────────┤
          │    Unit     │   100+ tests
          └─────────────┘
```

### 12.2 Unit Test Structure

```dart
// Domain layer tests (highest priority)
group('FinishWorkoutSession', () {
  late MockWorkoutRepository mockRepository;
  late MockUpdateStreak mockUpdateStreak;
  late MockCheckAchievements mockCheckAchievements;
  late MockCalculateXP mockCalculateXP;
  late FinishWorkoutSession useCase;

  setUp(() {
    mockRepository = MockWorkoutRepository();
    mockUpdateStreak = MockUpdateStreak();
    mockCheckAchievements = MockCheckAchievements();
    mockCalculateXP = MockCalculateXP();
    useCase = FinishWorkoutSession(
      mockRepository,
      mockUpdateStreak,
      mockCheckAchievements,
      mockCalculateXP,
    );
  });

  test('should finish session and calculate duration', () async {
    // Arrange
    final session = WorkoutSession(
      id: 'test-123',
      templateId: 'tpl-123',
      name: 'Test',
      startedAt: DateTime.now().subtract(const Duration(minutes: 42)),
    );
    when(() => mockRepository.finishSession(any)).thenAnswer((_) async => session);

    // Act
    final result = await useCase.execute('test-123');

    // Assert
    expect(result.isRight(), true);
    verify(() => mockRepository.finishSession('test-123')).called(1);
    verify(() => mockUpdateStreak.execute(any)).called(1);
    verify(() => mockCalculateXP.execute(any)).called(1);
    verify(() => mockCheckAchievements.execute(any)).called(1);
  });

  test('should return DatabaseFailure when repository fails', () async {
    // Arrange
    when(() => mockRepository.finishSession(any))
        .thenThrow(const DatabaseException('DB error'));

    // Act
    final result = await useCase.execute('test-123');

    // Assert
    expect(result.isLeft(), true);
    expect(result.fold((l) => l, (r) => null), isA<DatabaseFailure>());
  });
});
```

### 12.3 Widget Test Structure

```dart
testWidgets('ActiveWorkoutScreen shows timer and exercises', (tester) async {
  // Arrange
  final container = ProviderContainer(
    overrides: [
      activeWorkoutViewModelProvider.overrideWith(
        (ref) => ActiveWorkoutViewModel(mockStartSession, mockFinishSession)
          ..startWorkout('tpl-123'),
      ),
    ],
  );
  addTearDown(container.dispose);

  // Act
  await tester.pumpWidget(
    UncontrolledProviderScope(
      container: container,
      child: MaterialApp(home: const ActiveWorkoutScreen(templateId: 'tpl-123')),
    ),
  );
  await tester.pumpAndSettle();

  // Assert
  expect(find.byType(WorkoutTimer), findsOneWidget);
  expect(find.text('Supina Reta com Barra'), findsOneWidget);
  expect(find.text('Supina Inclinada com Halteres'), findsOneWidget);
});
```

---

## 13. PERFORMANCE ARCHITECTURE

### 13.1 Rendering Optimization

```dart
// Use const constructors wherever possible
class ExerciseCard extends StatelessWidget {
  const ExerciseCard({required this.exercise, super.key});

  // Selective rebuild with Riverpod
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final isCompleted = ref.watch(exerciseCompletedProvider(exercise.id));
    return AnimatedContainer(
      duration: const Duration(milliseconds: 200),
      color: isCompleted ? Colors.green.withOpacity(0.1) : null,
      child: ListTile(/* ... */),
    );
  }
}

// ListView.builder for long lists (history)
ListView.builder(
  itemCount: sessions.length,
  itemBuilder: (context, index) => SessionCard(session: sessions[index]),
)
```

### 13.2 Database Query Optimization

```dart
// Indexed queries only
// ❌ Bad: Full table scan
final all = await database.select(database.workoutSessions).get();

// ✅ Good: Filtered + ordered + limited
final recent = await database.select(database.workoutSessions)
  ..where((t) => t.userId.equals(userId))
  ..orderBy([(t) => OrderingTerm.desc(t.startedAt)])
  ..limit(20);
```

---

## 14. MONITORING ARCHITECTURE

### 14.1 Analytics Events

```dart
class AnalyticsEvents {
  static const appOpen = 'app_open';
  static const workoutStarted = 'workout_started';
  static const workoutCompleted = 'workout_completed';
  static const workoutCancelled = 'workout_cancelled';
  static const templateCreated = 'template_created';
  static const templateDeleted = 'template_deleted';
  static const achievementUnlocked = 'achievement_unlocked';
  static const streakUpdated = 'streak_updated';
  static const premiumPaywallViewed = 'premium_paywall_viewed';
  static const premiumPurchased = 'premium_purchased';
  static const exerciseLibraryOpened = 'exercise_library_opened';
  static const historyViewed = 'history_viewed';
  static const evolutionViewed = 'evolution_viewed';
}
```

### 14.2 Event Parameters

```dart
// workout_completed event
await analytics.logEvent(
  'workout_completed',
  parameters: {
    'duration_minutes': 42,
    'exercise_count': 6,
    'total_volume_kg': 2840.0,
    'xp_earned': 50,
    'achievements_unlocked': 1,
    'streak_count': 7,
  },
);
```

---

## 15. DECISIONS LOG

### 15.1 Architecture Decisions

| # | Decision | Rationale | Alternatives Considered |
|---|----------|-----------|----------------------|
| ADR-001 | Flutter for mobile | Single codebase, native perf, consistent UI | React Native |
| ADR-002 | Riverpod for state mgmt | Type-safe, testable, DI built-in | BLoC, Provider, GetX |
| ADR-003 | Drift for local DB | Type-safe SQL, code generation | Hive, Isar, sqflite |
| ADR-004 | Clean Architecture | Testable, maintainable, scalable | MVVM only |
| ADR-005 | Feature-based structure | Independent modules, easy to scale | Layer-based structure |
| ADR-006 | Offline-first MVP | No server dependency, fast launch | Cloud-first |
| ADR-007 | GoRouter for navigation | Declarative, deep linking support | AutoRoute, Navigator 2.0 |
| ADR-008 | Freezed for state classes | Immutability, sealed classes, copyWith | Manual implementations |

### 15.2 Future Re-evaluation Points

| Decision | Re-evaluate When |
|----------|-----------------|
| Drift → Isar | If query performance becomes bottleneck |
| Riverpod → BLoC | If team prefers stricter patterns |
| Single DB → Multiple | If database file grows > 50MB |
| Local-only → Cloud-first | When sync is implemented (Phase 3) |

---

## 16. DASHBOARD & COMPLIANCE IMPLEMENTED ARCHITECTURE

### 16.1 Authentication and Authorization

- **Authentication**: dashboard reutiliza o mesmo provedor de autenticação da API.
- **Authorization model**: `RBAC + tenant scope`.
- Toda operação de gestão exige:
  - `user_id` autenticado;
  - `gym_id` explícito no contexto;
  - validação de `role` e `permissions`.
- Tokens incluem claims mínimas para autorização:
  - `sub`, `role`, `permissions`, `gym_ids`.

### 16.2 Multi-Tenant Data Model

Entidades estruturais:

| Entity | Responsibility |
|--------|----------------|
| `gyms` | Tenant raiz da operação |
| `gym_memberships` | Vínculo `user x gym x role` |
| `permissions` | Matriz granular de autorização por papel |
| `consultation_slots` | Agenda operacional por profissional/tenant |

Regras-chave:

- Profissionais podem possuir múltiplos vínculos ativos em `gym_memberships`.
- Isolamento de dados obrigatório por `gym_id` em leitura/escrita de gestão.
- Operações cross-tenant só para perfis autorizados explicitamente.

### 16.3 Social Ranking Architecture (Opt-in)

- Leaderboard é **por academia** (`gym_id`) e por período (semanal/mensal).
- Entrada no ranking depende de consentimento explícito em `social_preferences`.
- Pipeline:
  1. eventos de treino alimentam cálculo de score;
  2. validações anti-abuso (caps, consistência temporal, deduplicação);
  3. snapshot em `leaderboard_snapshots`;
  4. API expõe somente participantes opt-in do tenant.
- Moderação:
  - `content_reports` + fila de revisão;
  - ações com trilha de auditoria.

### 16.4 LGPD Operational Architecture

Componentes:

| Component | Purpose |
|-----------|---------|
| Consent Ledger (versionado) | Guarda versão, finalidade e timestamp do consentimento |
| Privacy Requests | Fluxos de acesso/correção/exclusão/portabilidade/anonimização |
| Audit Logs | Registro imutável de ações críticas e decisões operacionais |
| Retention Jobs | Exclusão/anônimização programada por política |
| Incident Flow | Processo de resposta a incidente com evidência e timeline |

Diretrizes:

- Toda ação LGPD deve ser rastreável por `request_id`.
- Exportações e deleções devem ser idempotentes e auditáveis.
- SLA interno monitorado via painel de compliance.

### 16.5 Management Flow (Text Diagram)

```text
Dashboard (React)
  -> API Management Layer (/management/*)
    -> Authorization Gate (role + permission + gym_id)
      -> Tenant-scoped Data Access
        -> Domain Services (operations, ranking, privacy)
          -> Audit/Compliance Trail (audit_logs, privacy_requests)
```

### 16.6 Additional ADRs

| # | Decision | Rationale |
|---|----------|-----------|
| ADR-009 | Dashboard em aplicação separada (`dashboard/`) | Ciclo de release e stack web independentes |
| ADR-010 | RBAC com tenant obrigatório | Evita vazamento entre academias e simplifica auditoria |
| ADR-011 | Ranking somente opt-in por academia | Privacidade por padrão e relevância local |
| ADR-012 | LGPD operacional no V1 | Reduz risco legal e acelera vendas B2B |
| ADR-013 | MinIO como storage primário para assets | Já implementado; S3/R2 como alternativa futura |
| ADR-014 | `brand_version` string simples para cache invalidation | Simplicidade sobre complexidade no MVP |
| ADR-015 | `TenantConfig` singleton como única fonte de verdade tenant | Evita `if/else` espalhados pelo código |

---

## 17. BRANDING & WHITE-LABEL ARCHITECTURE

### 17.1 Overview

IronLog suporta dois modos de operação no app mobile:

| Modo | Descrição | Identificação |
|---|---|---|
| **Central** | App IronLog padrão, usuário escolhe academia | Sem `ACADEMY_SLUG` no build |
| **White-Label** | App customizado por academia | `--dart-define=ACADEMY_SLUG=nome` |

### 17.2 TenantConfig Resolution

```
Build Time: --dart-define ACADEMY_SLUG → assets/config/{slug}.json
Runtime:    GET /branding/public/{slug} → Remote branding config
Fallback:   IronBranding defaults (central mode)
```

See [APP_WHITE_LABEL_PLAN.md](../plans/APP_WHITE_LABEL_PLAN.md) for full details.

### 17.3 Asset Storage (MinIO)

```
ironlog-media/
└── brands/{gym_id}/
    ├── dashboard/     → logo.png, logo@2x.png, favicon.svg
    ├── app/           → logo.png, icon-1024.png, adaptive-bg.png, ...
    └── _manifest.json → version + asset paths (cache invalidation)
```

See [BRANDING_ARCHITECTURE.md](BRANDING_ARCHITECTURE.md) for full details.

### 17.4 Branding Data Model

`GymBrandingModel` extended with:
- Dashboard assets: `dashboard_logo_url`, `dashboard_logo_2x_url`, `favicon_url`
- App assets: `app_logo_url`, `app_icon_1024_url`, `app_adaptive_bg_url`, etc.
- Versioning: `brand_version` (auto-incremented on every asset change)

### 17.5 Dashboard Branding UI — IMPLEMENTED

The BrandingModule has been restructured into 5 tabbed sections:
1. **Identidade Visual** — app name, gym name, primary/secondary colors, support URL, onboarding message
2. **Logo do Dashboard** — 1x + 2x upload with preview, favicon upload
3. **Ícones do App** — splash logo, icon 1024 (auto-generates 192/512), adaptive icons
4. **Preview** — live preview of dashboard header, app splash, color palette
5. **Avançado** — brand version display, export/import JSON, reset to defaults with confirmation

### 17.6 Gamification Management — IMPLEMENTED

The GamificationModule has been expanded with 3 tabs:
- **Conquistas** — CRUD with categories (workout, streak, volume, social, special), pie chart by category
- **Regras de XP** — inline editable rules
- **Desafios** — Full CRUD: title, description, type (weekly/monthly/custom), target, XP bonus, dates, scope (gym/global), participant count, bar chart overview

### 17.7 Dashboard Overview Engagement — IMPLEMENTED

The OverviewModule now includes:
- Engagement stats row (avg streak, best streak, workouts today, activity rate, premium conversion)
- Alerts widget (premium expiring, pending reviews, GDPR requests, no-show spikes)

### 17.8 App White-Label — IMPLEMENTED

| Component | Status |
|---|---|
| `TenantConfig` singleton | ✅ Implemented with dart-define → bundle → API → central fallback |
| `TenantMode` enum | ✅ `central` / `whitelabel` |
| `TenantFeatures` flags | ✅ showAcademySelector, showGlobalRanking, showGlobalChallenges |
| Conditional academy selector | ✅ Only shown in central mode (onboarding) |
| Boot sequence | ✅ `TenantConfig.resolve()` called before `runApp()` |
| `tenantConfigProvider` | ✅ Available via Riverpod |
| `RuntimeBranding` extended | ✅ +12 fields: dashboard/app icons, adaptive icons, brand_version |

### 17.9 Cache Strategy

| Layer | Mechanism | Invalidation |
|---|---|---|
| Dashboard (browser) | `localStorage` key `branding_cache_v2` | `brand_version` change |
| App Flutter | `SharedPreferences` + `cacheDirectory` | `brand_version` change |
| Production CDN | Nginx/Cloudflare cache | Purge on upload |

---

**END OF ARCHITECTURE DOCUMENT**
