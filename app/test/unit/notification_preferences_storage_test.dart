import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/core/utils/local_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  group('Notification preferences storage', () {
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      await LocalStorage.init();
    });

    test('persists workout and streak notification settings', () async {
      await LocalStorage.setBool(
        StorageKeys.notificationsWorkoutReminderEnabled,
        true,
      );
      await LocalStorage.setInt(
        StorageKeys.notificationsWorkoutReminderHour,
        19,
      );
      await LocalStorage.setInt(
        StorageKeys.notificationsWorkoutReminderMinute,
        30,
      );
      await LocalStorage.setBool(
        StorageKeys.notificationsStreakWarningEnabled,
        false,
      );

      expect(
        LocalStorage.getBool(StorageKeys.notificationsWorkoutReminderEnabled),
        isTrue,
      );
      expect(
        LocalStorage.getInt(StorageKeys.notificationsWorkoutReminderHour),
        19,
      );
      expect(
        LocalStorage.getInt(StorageKeys.notificationsWorkoutReminderMinute),
        30,
      );
      expect(
        LocalStorage.getBool(StorageKeys.notificationsStreakWarningEnabled),
        isFalse,
      );
    });
  });
}
