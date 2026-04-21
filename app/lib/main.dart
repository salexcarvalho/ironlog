import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'shared/router/app_router.dart';
import 'core/theme/app_theme.dart';
import 'shared/database/app_database.dart';
import 'shared/di/providers.dart';
import 'core/config/app_env.dart';
import 'core/config/tenant_config.dart';
import 'core/i18n/app_i18n.dart';
import 'core/utils/local_storage.dart';
import 'core/services/cloud_sync_service.dart';
import 'core/services/notification_service.dart';
import 'core/branding/iron_branding.dart';
import 'features/auth/data/session_storage.dart';
import 'features/auth/domain/entities/auth_session.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Initialize local storage
  await LocalStorage.init();

  // Resolve tenant configuration (dart-define → bundle → API → central)
  // The resolved config is stored in TenantConfig.instance and accessed
  // via tenantConfigProvider throughout the app.
  await TenantConfig.resolve();

  final restoredSession = AuthSessionStorage.restore();
  await NotificationService().initialize();
  await _initializeCloudSync(restoredSession);

  // Initialize database
  final database = AppDatabase();

  // Ensure seeds are up-to-date on existing databases.
  await database.seedMuscleGroups();
  await database.seedAchievements();
  await database.seedExercises();

  // Restore intro + onboarding state from storage
  final hasSeenIntro = LocalStorage.getBool(StorageKeys.hasSeenIntro);
  final hasSeenOnboarding = LocalStorage.getBool(StorageKeys.hasSeenOnboarding);
  final savedLocaleCode = LocalStorage.getString(StorageKeys.appLocale) ?? 'pt';
  final locale = AppI18n.supportedLocales.any(
    (l) => l.languageCode == savedLocaleCode,
  )
      ? Locale(savedLocaleCode)
      : const Locale('pt');

  runApp(
    ProviderScope(
      overrides: [
        databaseProvider.overrideWithValue(database),
        hasSeenIntroProvider.overrideWith((ref) => hasSeenIntro),
        hasSeenOnboardingProvider.overrideWith((ref) => hasSeenOnboarding),
        authSessionProvider.overrideWith((ref) => restoredSession),
        appLocaleProvider.overrideWith((ref) => locale),
      ],
      child: const AppRoot(),
    ),
  );
}

Future<void> _initializeCloudSync(AuthSession? session) async {
  if (!AppEnv.enableCloudSync) return;

  final baseUrl = AppEnv.apiBaseUrl.trim();
  if (baseUrl.isEmpty) return;

  final tokenFromSession = session?.tokens.accessToken.trim() ?? '';
  final tokenFromEnv = AppEnv.apiAuthToken.trim();
  final tokenFromStorage =
      LocalStorage.getString(StorageKeys.cloudSyncAuthToken)?.trim() ?? '';
  final authToken = tokenFromSession.isNotEmpty
      ? tokenFromSession
      : (tokenFromEnv.isNotEmpty ? tokenFromEnv : tokenFromStorage);

  if (authToken.isEmpty) return;

  await CloudSyncService().initialize(
    baseUrl: baseUrl,
    authToken: authToken,
    isPremium: session?.user.isPremium ?? AppEnv.apiSyncPremium,
  );
}

class AppRoot extends ConsumerStatefulWidget {
  const AppRoot({super.key});

  @override
  ConsumerState<AppRoot> createState() => _AppRootState();
}

class _AppRootState extends ConsumerState<AppRoot> {
  @override
  void initState() {
    super.initState();
    Future.microtask(() {
      final session = ref.read(authSessionProvider);
      ref.read(runtimeBrandingProvider.notifier).load(session);
    });
  }

  @override
  Widget build(BuildContext context) {
    ref.listen<AuthSession?>(authSessionProvider, (previous, next) {
      ref.read(runtimeBrandingProvider.notifier).load(next);
    });

    final router = appRouter(ref);
    final appLocale = ref.watch(appLocaleProvider);
    final branding = ref.watch(runtimeBrandingProvider);
    final theme = AppTheme.dark(branding: branding);

    return MaterialApp.router(
      title:
          branding.appName.isNotEmpty ? branding.appName : IronBranding.appName,
      debugShowCheckedModeBanner: false,
      theme: theme,
      darkTheme: theme,
      themeMode: ThemeMode.dark,
      locale: appLocale,
      supportedLocales: AppI18n.supportedLocales,
      localizationsDelegates: const [
        AppI18n.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      routerConfig: router,
    );
  }
}
