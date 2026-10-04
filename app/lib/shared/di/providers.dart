/// Riverpod providers — Dependency Injection container.
///
/// All repositories, use cases, and services are provided via Riverpod.
library;

import 'dart:async';

import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/branding/runtime_branding.dart';
import '../../core/config/tenant_config.dart';
import '../../core/services/cloud_backup_service.dart';
import '../../core/services/cloud_restore_service.dart';
import '../../core/services/health_sync_service.dart';
import '../../core/services/troca_de_conta_service.dart';
import '../../features/auth/data/repositories/auth_repository_impl.dart';
import '../../features/auth/domain/entities/auth_session.dart';
import '../../features/auth/domain/repositories/auth_repository.dart';
import '../../features/evolution/domain/services/ai_progression_service.dart';
import '../../features/gamification/data/repositories/gamification_repository_impl.dart';
import '../../features/gamification/domain/repositories/gamification_repository.dart';
import '../../features/marketplace/data/repositories/marketplace_repository_impl.dart';
import '../../features/marketplace/domain/repositories/marketplace_repository.dart';
import '../../features/premium/data/repositories/premium_repository_impl.dart';
import '../../features/premium/data/repositories/premium_repository_revenuecat.dart';
import '../../features/premium/domain/repositories/premium_repository.dart';
import '../../features/profile/data/repositories/user_profile_repository_impl.dart';
import '../../features/profile/domain/repositories/user_profile_repository.dart';
import '../../features/whitelabel/data/repositories/whitelabel_repository_impl.dart';
import '../../features/whitelabel/domain/repositories/whitelabel_repository.dart';
import '../../features/workouts/data/repositories/exercise_repository_impl.dart';
import '../../features/workouts/data/repositories/workout_session_repository_impl.dart';
import '../../features/workouts/data/repositories/workout_template_repository_impl.dart';
import '../../features/workouts/domain/repositories/exercise_repository.dart';
import '../../features/workouts/domain/repositories/workout_session_repository.dart';
import '../../features/workouts/domain/repositories/workout_template_repository.dart';
import '../database/app_database.dart';

// ── Infrastructure Providers ──

/// The SQLite database instance.
final databaseProvider = Provider<AppDatabase>((ref) {
  throw UnimplementedError(
      'Database should be provided via ProviderScope override');
});

// ── Repository Providers ──

/// User profile repository.
final userProfileRepositoryProvider = Provider<UserProfileRepository>((ref) {
  final db = ref.watch(databaseProvider);
  return UserProfileRepositoryImpl(db);
});

/// Current user ID provider — read from profile at runtime.
final currentUserIdProvider = FutureProvider<String>((ref) async {
  final profileRepo = ref.watch(userProfileRepositoryProvider);
  final profile = await profileRepo.getProfile();
  return profile?.id ?? 'local';
});

/// Exercise repository.
final exerciseRepositoryProvider = Provider<ExerciseRepository>((ref) {
  final db = ref.watch(databaseProvider);
  return ExerciseRepositoryImpl(db);
});

/// Workout template repository.
final workoutTemplateRepositoryProvider =
    Provider<WorkoutTemplateRepository>((ref) {
  final db = ref.watch(databaseProvider);
  return WorkoutTemplateRepositoryImpl(db);
});

/// Workout session repository.
final workoutSessionRepositoryProvider =
    Provider<WorkoutSessionRepository>((ref) {
  final db = ref.watch(databaseProvider);
  return WorkoutSessionRepositoryImpl(db);
});

/// Gamification repository.
final gamificationRepositoryProvider = Provider<GamificationRepository>((ref) {
  final db = ref.watch(databaseProvider);
  return GamificationRepositoryImpl(db);
});

// ── Premium Provider (Phase 3) ──

/// Premium repository.
/// - Default: stub implementation (development)
/// - Production: enable with `--dart-define=USE_REVENUECAT=true`
///   and `--dart-define=REVENUECAT_API_KEY=<key>`.
final premiumRepositoryProvider = Provider<PremiumRepository>((ref) {
  const useRevenueCat =
      bool.fromEnvironment('USE_REVENUECAT');
  const revenueCatApiKey = String.fromEnvironment('REVENUECAT_API_KEY');

  if (useRevenueCat && revenueCatApiKey.isNotEmpty) {
    final repo = PremiumRepositoryRevenueCat();
    unawaited(repo.initialize(revenueCatApiKey));
    return repo;
  }

  return const PremiumRepositoryStub();
});

// ── Auth Providers ──

/// Marketplace de consultorias (API).
///
/// A feature não tinha camada de dados: as telas chamavam `http.get` direto,
/// pulando domínio e dados. `APP_PLAN.md` §5.1 define
/// Presentation → Domain → Data → Infrastructure.
final marketplaceRepositoryProvider = Provider<MarketplaceRepository>((ref) {
  final session = ref.watch(authSessionProvider);
  return MarketplaceRepositoryImpl(
    tokenProvider: () => session?.tokens.accessToken,
  );
});

/// Configuração white-label da academia (API).
final whitelabelRepositoryProvider = Provider<WhitelabelRepository>((ref) {
  final session = ref.watch(authSessionProvider);
  return WhitelabelRepositoryImpl(
    tokenProvider: () => session?.tokens.accessToken,
  );
});

/// Authentication repository (API).
final authRepositoryProvider = Provider<AuthRepository>((ref) {
  return const AuthRepositoryImpl();
});

/// Current authenticated session (null when logged out).
final authSessionProvider = StateProvider<AuthSession?>((ref) => null);

/// Runtime branding resolved from tenant context.
final runtimeBrandingProvider =
    StateNotifierProvider<RuntimeBrandingNotifier, RuntimeBranding>((ref) {
  return RuntimeBrandingNotifier();
});

/// Tenant configuration (central vs white-label mode).
final tenantConfigProvider = Provider<TenantConfig>((ref) {
  return TenantConfig.instance;
});

/// Cloud restore service used after account login.
final cloudRestoreServiceProvider = Provider<CloudRestoreService>((ref) {
  final database = ref.watch(databaseProvider);
  return CloudRestoreService(database);
});

/// Envio do que ainda está só no aparelho. O par do restore: sem ele, o app
/// restaurava de uma nuvem que nunca recebia nada.
final cloudBackupServiceProvider = Provider<CloudBackupService>((ref) {
  final database = ref.watch(databaseProvider);
  return CloudBackupService(database);
});

/// Guarda contra dado de uma conta aparecer na seguinte, no mesmo aparelho.
final trocaDeContaServiceProvider = Provider<TrocaDeContaService>((ref) {
  final database = ref.watch(databaseProvider);
  return TrocaDeContaService(database);
});

/// Health/Fit sync service.
final healthSyncServiceProvider = Provider<HealthSyncService>((ref) {
  final database = ref.watch(databaseProvider);
  return HealthSyncService(database);
});

// ── Onboarding State ──

/// Whether the user has seen the intro (first-launch presentation).
final hasSeenIntroProvider = StateProvider<bool>((ref) => false);

/// Whether the user has completed onboarding.
final hasSeenOnboardingProvider = StateProvider<bool>((ref) => false);

/// Current app locale (for i18n).
final appLocaleProvider = StateProvider<Locale>((ref) => const Locale('pt'));

// ── Role / Access Control ──

/// Whether the logged-in user can access White-Label Studio features.
final canAccessWhitelabelProvider = Provider<bool>((ref) {
  final user = ref.watch(authSessionProvider)?.user;
  return user?.canAccessWhitelabel ?? false;
});

// ── AI Workout Hint ──

/// Returns the top AI progression suggestion for the current user.
/// Null when there is no relevant hint (e.g. trained today, no history).
final aiWorkoutHintProvider = FutureProvider<AiSuggestion?>((ref) async {
  final sessionRepo = ref.watch(workoutSessionRepositoryProvider);
  final session = ref.read(authSessionProvider);
  final weeklyGoal = session?.user.weeklyGoal ?? 4;

  final sessions = await sessionRepo.getHistory(
    from: DateTime.now().subtract(const Duration(days: 14)),
  );
  if (sessions.isEmpty) return null;

  final sessionsLast7 = sessions
      .where((s) => DateTime.now().difference(s.startedAt).inDays <= 7)
      .length;

  if (sessionsLast7 < weeklyGoal) {
    final remaining = weeklyGoal - sessionsLast7;
    return AiSuggestion(
      code: 'frequency_gap',
      title: 'Hora de treinar!',
      description:
          'Você fez $sessionsLast7 de $weeklyGoal treinos esta semana. '
          'Faltam $remaining para bater sua meta.',
      priority: 100,
    );
  }

  final lastSession =
      sessions.map((s) => s.startedAt).reduce((a, b) => a.isAfter(b) ? a : b);
  final daysSince = DateTime.now().difference(lastSession).inDays;

  if (daysSince >= 2) {
    return AiSuggestion(
      code: 'days_off',
      title: 'Você está há $daysSince dias sem treinar',
      description:
          'Mantenha o ritmo — um treino curto hoje já conta para sua meta.',
      priority: 90,
    );
  }

  return null;
});

// ── Yearly Progress ──

/// Yearly workout goal and current year's completed session count.
/// Returns a record (yearlyGoal, yearlyProgress).
/// yearlyGoal == 0 means no goal is set — consumers should hide progress UI.
final yearlyProgressProvider = FutureProvider<(int, int)>((ref) async {
  final profileRepo = ref.watch(userProfileRepositoryProvider);
  final sessionRepo = ref.watch(workoutSessionRepositoryProvider);

  final profile = await profileRepo.getProfile();
  final yearlyGoal = profile?.yearlyGoal ?? 0;
  if (yearlyGoal == 0) return (0, 0);

  final sessions = await sessionRepo.getHistory();
  final currentYear = DateTime.now().year;
  final count = sessions.where((s) => s.startedAt.year == currentYear).length;

  return (yearlyGoal, count);
});
