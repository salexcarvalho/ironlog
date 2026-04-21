/// Compile-time environment configuration.
///
/// Configure with:
/// `flutter run --dart-define-from-file=env/dev.json`
class AppEnv {
  AppEnv._();

  /// Enables cloud sync bootstrap on app startup.
  static const enableCloudSync = bool.fromEnvironment('ENABLE_CLOUD_SYNC');

  /// API base URL used by CloudSyncService.
  ///
  /// Example:
  /// - Linux/WSL: `http://localhost:8000`
  /// - Android emulator: `http://10.0.2.2:8000`
  static const apiBaseUrl = String.fromEnvironment('API_BASE_URL');

  /// Bearer token used by CloudSyncService.
  static const apiAuthToken = String.fromEnvironment('API_AUTH_TOKEN');

  /// Overrides premium gating for local integration tests.
  static const apiSyncPremium = bool.fromEnvironment('API_SYNC_PREMIUM');
}
