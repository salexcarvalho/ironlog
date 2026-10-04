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

  /// Política de privacidade e termos, exigidos por `PDR.md` NFR-042 e pelas
  /// duas lojas na tela de assinatura.
  ///
  /// Ficam aqui, e não fixos no código, porque cada academia white-label publica
  /// os seus. Sem valor definido a tela não mostra o link — botão que não abre
  /// nada é pior do que botão nenhum, e era exatamente o que existia.
  static const privacyPolicyUrl = String.fromEnvironment('PRIVACY_POLICY_URL');
  static const termsOfUseUrl = String.fromEnvironment('TERMS_OF_USE_URL');
}
