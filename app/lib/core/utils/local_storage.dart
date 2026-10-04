import 'package:shared_preferences/shared_preferences.dart';

/// Persistent storage for app flags and settings.
/// Keys used across the app.
class StorageKeys {
  StorageKeys._();

  static const hasSeenIntro = 'has_seen_intro';
  static const hasSeenOnboarding = 'has_seen_onboarding';
  static const hasSeenTutorial = 'has_seen_tutorial';
  static const userId = 'user_id';
  static const lastSyncAt = 'last_sync_at';
  static const cloudSyncAuthToken = 'cloud_sync_auth_token';
  static const disclaimerAccepted = 'disclaimer_accepted';
  static const authProvider = 'auth_provider';
  static const authAccessToken = 'auth_access_token';
  static const authRefreshToken = 'auth_refresh_token';
  static const authIssuedAtEpoch = 'auth_issued_at_epoch';
  static const authExpiresInSeconds = 'auth_expires_in_seconds';
  static const authUserId = 'auth_user_id';

  /// De quem são os dados que estão no banco local.
  ///
  /// Separada de [authUserId] de propósito: aquela é apagada no logout, e é
  /// justamente depois do logout que precisamos saber de quem era o histórico
  /// que ficou no aparelho.
  static const localDataOwnerId = 'local_data_owner_id';
  static const authUserName = 'auth_user_name';
  static const authUserEmail = 'auth_user_email';
  static const authUserAvatarUrl = 'auth_user_avatar_url';
  static const authUserIsPremium = 'auth_user_is_premium';
  static const authUserRole = 'auth_user_role';
  static const appLocale = 'app_locale';

  // Notification preferences
  static const notificationsWorkoutReminderEnabled =
      'notifications_workout_reminder_enabled';
  static const notificationsWorkoutReminderHour =
      'notifications_workout_reminder_hour';
  static const notificationsWorkoutReminderMinute =
      'notifications_workout_reminder_minute';
  static const notificationsStreakWarningEnabled =
      'notifications_streak_warning_enabled';
  static const notificationsStreakWarningHour =
      'notifications_streak_warning_hour';
  static const notificationsStreakWarningMinute =
      'notifications_streak_warning_minute';
  static const notificationsAchievementEnabled =
      'notifications_achievement_enabled';
}

/// Simple key-value storage backed by SharedPreferences.
class LocalStorage {
  static SharedPreferences? _instance;

  /// Initialize storage. Call once at app startup.
  static Future<void> init() async {
    _instance = await SharedPreferences.getInstance();
  }

  static SharedPreferences get _storage {
    if (_instance == null) {
      throw StateError('LocalStorage not initialized. Call init() first.');
    }
    return _instance!;
  }

  // ── Bool ──

  static Future<bool> setBool(String key, bool value) =>
      _storage.setBool(key, value);

  static bool getBool(String key, {bool defaultValue = false}) =>
      _storage.getBool(key) ?? defaultValue;

  // ── String ──

  static Future<bool> setString(String key, String value) =>
      _storage.setString(key, value);

  static String? getString(String key) => _storage.getString(key);

  // ── Int ──

  static Future<bool> setInt(String key, int value) =>
      _storage.setInt(key, value);

  static int getInt(String key, {int defaultValue = 0}) =>
      _storage.getInt(key) ?? defaultValue;

  // ── Double ──

  static Future<bool> setDouble(String key, double value) =>
      _storage.setDouble(key, value);

  static double getDouble(String key, {double defaultValue = 0.0}) =>
      _storage.getDouble(key) ?? defaultValue;

  // ── Remove ──

  static Future<bool> remove(String key) => _storage.remove(key);

  /// Clear all stored data.
  static Future<bool> clear() => _storage.clear();
}
