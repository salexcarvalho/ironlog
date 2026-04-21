import 'dart:io';

import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:timezone/timezone.dart' as tz;
import 'package:timezone/data/latest_all.dart' as tz_data;

import '../branding/iron_branding.dart';

/// Notification service for the app.
///
/// Handles:
/// - Daily workout reminders
/// - Streak preservation warnings
/// - Achievement celebrations
class NotificationService {
  static final NotificationService _instance = NotificationService._internal();
  factory NotificationService() => _instance;
  NotificationService._internal();

  final FlutterLocalNotificationsPlugin _plugin =
      FlutterLocalNotificationsPlugin();

  bool _initialized = false;

  /// Initialize notification service.
  Future<void> initialize() async {
    if (_initialized) return;

    // Initialize timezone data
    tz_data.initializeTimeZones();

    // Android settings
    const androidSettings =
        AndroidInitializationSettings('@mipmap/ic_launcher');

    // iOS settings
    const iosSettings = DarwinInitializationSettings(
      requestAlertPermission: true,
      requestBadgePermission: true,
      requestSoundPermission: true,
    );

    const settings = InitializationSettings(
      android: androidSettings,
      iOS: iosSettings,
    );

    await _plugin.initialize(settings);

    _initialized = true;
  }

  /// Request notification permissions.
  Future<bool> requestPermissions() async {
    if (!_initialized) await initialize();

    final androidGranted = await _plugin
        .resolvePlatformSpecificImplementation<
            AndroidFlutterLocalNotificationsPlugin>()
        ?.requestNotificationsPermission();

    final iosGranted = await _plugin
        .resolvePlatformSpecificImplementation<
            IOSFlutterLocalNotificationsPlugin>()
        ?.requestPermissions(
          alert: true,
          badge: true,
          sound: true,
        );

    if (Platform.isAndroid) {
      // On older Android versions, plugin may return null because runtime
      // permission is not required.
      return androidGranted ?? true;
    }
    if (Platform.isIOS) {
      return iosGranted ?? false;
    }

    // Fallback for other platforms.
    return (androidGranted ?? false) || (iosGranted ?? false);
  }

  /// Schedule daily workout reminder.
  Future<void> scheduleWorkoutReminder({
    required int hour,
    required int minute,
    required String message,
  }) async {
    if (!_initialized) await initialize();

    await _plugin.zonedSchedule(
      0, // Daily reminder ID
      '${IronBranding.appName} 💪',
      message,
      _nextInstanceOfTime(hour, minute),
      const NotificationDetails(
        android: AndroidNotificationDetails(
          'workout_reminder',
          'Lembrete de Treino',
          channelDescription: 'Lembrete diário para registrar seu treino',
          importance: Importance.high,
          priority: Priority.high,
          icon: '@mipmap/ic_launcher',
        ),
        iOS: DarwinNotificationDetails(
          presentAlert: true,
          presentBadge: true,
          presentSound: true,
        ),
      ),
      androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
      matchDateTimeComponents: DateTimeComponents.time,
      uiLocalNotificationDateInterpretation:
          UILocalNotificationDateInterpretation.absoluteTime,
    );
  }

  /// Schedule streak preservation warning (evening if no workout logged).
  Future<void> scheduleStreakWarning({
    required int hour,
    required int minute,
  }) async {
    if (!_initialized) await initialize();

    await _plugin.zonedSchedule(
      1, // Streak warning ID
      '${IronBranding.appName} 🔥',
      'Não perca sua sequência! Registre seu treino de hoje.',
      _nextInstanceOfTime(hour, minute),
      const NotificationDetails(
        android: AndroidNotificationDetails(
          'streak_warning',
          'Alerta de Sequência',
          channelDescription: 'Alerta para não perder sua sequência de treinos',
          importance: Importance.high,
          priority: Priority.high,
          icon: '@mipmap/ic_launcher',
        ),
        iOS: DarwinNotificationDetails(
          presentAlert: true,
          presentBadge: true,
          presentSound: true,
        ),
      ),
      androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
      matchDateTimeComponents: DateTimeComponents.time,
      uiLocalNotificationDateInterpretation:
          UILocalNotificationDateInterpretation.absoluteTime,
    );
  }

  /// Show achievement unlocked notification immediately.
  Future<void> showAchievementNotification({
    required String title,
    required String body,
  }) async {
    if (!_initialized) await initialize();

    await _plugin.show(
      2, // Achievement notification ID
      '🏆 $title',
      body,
      const NotificationDetails(
        android: AndroidNotificationDetails(
          'achievements',
          'Conquistas',
          channelDescription: 'Notificações de conquistas desbloqueadas',
          importance: Importance.high,
          priority: Priority.high,
          icon: '@mipmap/ic_launcher',
        ),
        iOS: DarwinNotificationDetails(
          presentAlert: true,
          presentBadge: true,
          presentSound: true,
        ),
      ),
    );
  }

  /// Cancel all scheduled notifications.
  Future<void> cancelAll() async {
    await _plugin.cancelAll();
  }

  /// Cancel a specific notification by ID.
  Future<void> cancel(int id) async {
    await _plugin.cancel(id);
  }

  /// Get next instance of a specific time.
  tz.TZDateTime _nextInstanceOfTime(int hour, int minute) {
    final now = tz.TZDateTime.now(tz.local);
    var scheduledDate = tz.TZDateTime(
      tz.local,
      now.year,
      now.month,
      now.day,
      hour,
      minute,
    );

    if (scheduledDate.isBefore(now)) {
      scheduledDate = scheduledDate.add(const Duration(days: 1));
    }

    return scheduledDate;
  }
}
