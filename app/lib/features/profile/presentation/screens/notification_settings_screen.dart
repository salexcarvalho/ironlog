import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/branding/branding_view.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/services/notification_service.dart';
import '../../../../core/utils/local_storage.dart';
import '../../../../shared/di/providers.dart';

/// Settings screen for push notifications.
class NotificationSettingsScreen extends ConsumerStatefulWidget {
  const NotificationSettingsScreen({super.key});

  @override
  ConsumerState<NotificationSettingsScreen> createState() =>
      _NotificationSettingsScreenState();
}

class _NotificationSettingsScreenState
    extends ConsumerState<NotificationSettingsScreen> {
  final NotificationService _notificationService = NotificationService();

  bool _workoutReminderEnabled = false;
  int _workoutReminderHour = 18;
  int _workoutReminderMinute = 0;

  bool _streakWarningEnabled = true;
  int _streakWarningHour = 20;
  int _streakWarningMinute = 0;

  bool _achievementNotificationsEnabled = true;

  @override
  void initState() {
    super.initState();
    _loadSettings();
  }

  Future<void> _loadSettings() async {
    setState(() {
      _workoutReminderEnabled = LocalStorage.getBool(
        StorageKeys.notificationsWorkoutReminderEnabled,
      );
      _workoutReminderHour = LocalStorage.getInt(
        StorageKeys.notificationsWorkoutReminderHour,
        defaultValue: 18,
      );
      _workoutReminderMinute = LocalStorage.getInt(
        StorageKeys.notificationsWorkoutReminderMinute,
        defaultValue: 0,
      );

      _streakWarningEnabled = LocalStorage.getBool(
        StorageKeys.notificationsStreakWarningEnabled,
        defaultValue: true,
      );
      _streakWarningHour = LocalStorage.getInt(
        StorageKeys.notificationsStreakWarningHour,
        defaultValue: 20,
      );
      _streakWarningMinute = LocalStorage.getInt(
        StorageKeys.notificationsStreakWarningMinute,
        defaultValue: 0,
      );

      _achievementNotificationsEnabled = LocalStorage.getBool(
        StorageKeys.notificationsAchievementEnabled,
        defaultValue: true,
      );
    });

    await _saveSettings();
  }

  Future<void> _saveSettings() async {
    await LocalStorage.setBool(
      StorageKeys.notificationsWorkoutReminderEnabled,
      _workoutReminderEnabled,
    );
    await LocalStorage.setInt(
      StorageKeys.notificationsWorkoutReminderHour,
      _workoutReminderHour,
    );
    await LocalStorage.setInt(
      StorageKeys.notificationsWorkoutReminderMinute,
      _workoutReminderMinute,
    );

    await LocalStorage.setBool(
      StorageKeys.notificationsStreakWarningEnabled,
      _streakWarningEnabled,
    );
    await LocalStorage.setInt(
      StorageKeys.notificationsStreakWarningHour,
      _streakWarningHour,
    );
    await LocalStorage.setInt(
      StorageKeys.notificationsStreakWarningMinute,
      _streakWarningMinute,
    );

    await LocalStorage.setBool(
      StorageKeys.notificationsAchievementEnabled,
      _achievementNotificationsEnabled,
    );

    await _notificationService.cancel(0);
    await _notificationService.cancel(1);

    if (_workoutReminderEnabled) {
      await _notificationService.scheduleWorkoutReminder(
        hour: _workoutReminderHour,
        minute: _workoutReminderMinute,
        message: 'Hora de registrar seu treino! 💪',
      );
    }

    if (_streakWarningEnabled) {
      await _notificationService.scheduleStreakWarning(
        hour: _streakWarningHour,
        minute: _streakWarningMinute,
      );
    }
  }

  Future<bool> _ensureNotificationPermission() async {
    final granted = await _notificationService.requestPermissions();
    if (!granted && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Permissão de notificação negada'),
        ),
      );
    }
    return granted;
  }

  @override
  Widget build(BuildContext context) {
    final branding = ref.watch(runtimeBrandingProvider);
    final appName = BrandingView.resolveAppName(branding);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Notificações'),
      ),
      body: ListView(
        children: [
          // ── Workout Reminder ──
          _buildSectionHeader(context, 'Lembrete de Treino'),
          SwitchListTile(
            title: const Text('Lembrete diário'),
            subtitle: Text(
              'Todo dia às ${_workoutReminderHour.toString().padLeft(2, '0')}:${_workoutReminderMinute.toString().padLeft(2, '0')}',
            ),
            value: _workoutReminderEnabled,
            onChanged: (value) async {
              setState(() => _workoutReminderEnabled = value);
              if (value) {
                final granted = await _ensureNotificationPermission();
                if (granted) {
                  await _saveSettings();
                } else {
                  setState(() => _workoutReminderEnabled = false);
                  await _saveSettings();
                }
              } else {
                await _notificationService.cancel(0);
                await _saveSettings();
              }
            },
          ),
          if (_workoutReminderEnabled)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: IronSpacing.lg),
              child: Row(
                children: [
                  Expanded(
                      child: _buildTimePicker('Hora', _workoutReminderHour, 23,
                          (v) => setState(() => _workoutReminderHour = v))),
                  const SizedBox(width: IronSpacing.md),
                  Expanded(
                      child: _buildTimePicker(
                          'Minuto',
                          _workoutReminderMinute,
                          59,
                          (v) => setState(() => _workoutReminderMinute = v))),
                ],
              ),
            ),

          const Divider(),

          // ── Streak Warning ──
          _buildSectionHeader(context, 'Alerta de Sequência'),
          SwitchListTile(
            title: const Text('Alerta de risco de perder streak'),
            subtitle: const Text('Às 20:00 se ainda não treinou'),
            value: _streakWarningEnabled,
            onChanged: (value) async {
              setState(() => _streakWarningEnabled = value);
              if (value) {
                final granted = await _ensureNotificationPermission();
                if (granted) {
                  await _saveSettings();
                } else {
                  setState(() => _streakWarningEnabled = false);
                  await _saveSettings();
                }
              } else {
                await _notificationService.cancel(1);
                await _saveSettings();
              }
            },
          ),

          const Divider(),

          // ── Achievements ──
          _buildSectionHeader(context, 'Conquistas'),
          SwitchListTile(
            title: const Text('Notificações de conquistas'),
            subtitle: const Text('Celebrar quando desbloquear uma conquista'),
            value: _achievementNotificationsEnabled,
            onChanged: (value) async {
              setState(() => _achievementNotificationsEnabled = value);
              if (value) {
                final granted = await _ensureNotificationPermission();
                if (!granted) {
                  setState(() => _achievementNotificationsEnabled = false);
                }
              }
              await _saveSettings();
            },
          ),

          const Divider(),

          // ── Test Notification ──
          Padding(
            padding: const EdgeInsets.all(IronSpacing.md),
            child: ElevatedButton.icon(
              onPressed: () {
                _notificationService.showAchievementNotification(
                  title: 'Teste de Notificação',
                  body:
                      'Esta é uma notificação de teste do $appName!',
                );
              },
              icon: const Icon(Icons.notifications_active),
              label: const Text('Testar Notificação'),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSectionHeader(BuildContext context, String title) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(
        IronSpacing.lg,
        IronSpacing.lg,
        IronSpacing.lg,
        IronSpacing.sm,
      ),
      child: Text(
        title,
        style: Theme.of(context).textTheme.titleMedium?.copyWith(
              color: IronColors.orange,
              fontWeight: FontWeight.bold,
            ),
      ),
    );
  }

  Widget _buildTimePicker(
    String label,
    int value,
    int max,
    ValueChanged<int> onChanged,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: Theme.of(context).textTheme.bodySmall),
        const SizedBox(height: 4),
        DropdownButton<int>(
          value: value,
          isExpanded: true,
          items: List.generate(
            max + 1,
            (i) => DropdownMenuItem(
              value: i,
              child: Text(i.toString().padLeft(2, '0')),
            ),
          ),
          onChanged: (v) async {
            onChanged(v ?? 0);
            await _saveSettings();
          },
        ),
      ],
    );
  }
}
