import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../core/i18n/app_i18n.dart';
import '../../../../core/services/health_sync_service.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';

class HealthSyncScreen extends ConsumerStatefulWidget {
  const HealthSyncScreen({super.key});

  @override
  ConsumerState<HealthSyncScreen> createState() => _HealthSyncScreenState();
}

class _HealthSyncScreenState extends ConsumerState<HealthSyncScreen> {
  HealthDailySnapshot? _today;
  List<HealthDailySnapshot> _recent = [];
  bool _isLoading = true;
  bool _isSyncing = false;
  bool _connected = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadInitial();
  }

  Future<void> _loadInitial() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    final service = ref.read(healthSyncServiceProvider);
    final userId = _currentUserId();

    try {
      final today = await service.loadToday(userId: userId);
      final recent = await service.recent(userId: userId);
      setState(() {
        _today = today;
        _recent = recent;
        _connected = today != null;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _error = e.toString();
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final i18n = AppI18n.of(context);

    return Scaffold(
      appBar: AppBar(
        title: Text(i18n.t('health_title')),
      ),
      body: _isLoading
          ? const AsyncLoadingView(
              topSpacing: 140,
              message: 'Carregando sincronização de saúde...',
            )
          : RefreshIndicator(
              onRefresh: _loadInitial,
              child: ListView(
                padding: const EdgeInsets.all(IronSpacing.md),
                children: [
                  if (_error != null) ...[
                    AsyncErrorView(
                      message: '${i18n.t('health_error_title')}: $_error',
                      compact: true,
                      onRetry: _loadInitial,
                    ),
                    const SizedBox(height: IronSpacing.md),
                  ],
                  _buildStatusCard(context, i18n),
                  const SizedBox(height: IronSpacing.md),
                  _buildTodayMetrics(context, i18n),
                  const SizedBox(height: IronSpacing.md),
                  _buildRecentList(context, i18n),
                ],
              ),
            ),
    );
  }

  Widget _buildStatusCard(BuildContext context, AppI18n i18n) {
    final platform = Platform.isIOS
        ? i18n.t('health_platform_ios')
        : i18n.t('health_platform_android');
    return _InfoCard(
      icon: Icons.favorite_outline,
      title: i18n.t('health_status_title'),
      subtitle: _connected
          ? i18n.t('health_status_connected')
          : i18n.t('health_status_not_connected'),
      trailing: Wrap(
        spacing: 8,
        children: [
          OutlinedButton(
            onPressed: _isSyncing ? null : _connect,
            child: Text(i18n.t('health_connect_button')),
          ),
          ElevatedButton.icon(
            onPressed: _isSyncing ? null : _syncNow,
            icon: _isSyncing
                ? const SizedBox(
                    width: 14,
                    height: 14,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.sync),
            label: Text(i18n.t('health_sync_now_button')),
          ),
        ],
      ),
      footer: Text(
        '${i18n.t('health_source_label')}: $platform',
        style: Theme.of(context).textTheme.bodySmall,
      ),
    );
  }

  Widget _buildTodayMetrics(BuildContext context, AppI18n i18n) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              i18n.t('health_today_title'),
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: IronSpacing.md),
            Row(
              children: [
                Expanded(
                  child: _MetricTile(
                    icon: Icons.directions_walk,
                    label: i18n.t('health_steps_label'),
                    value: '${_today?.steps ?? 0}',
                  ),
                ),
                const SizedBox(width: IronSpacing.md),
                Expanded(
                  child: _MetricTile(
                    icon: Icons.local_fire_department_outlined,
                    label: i18n.t('health_calories_label'),
                    value: (_today?.activeEnergyKcal ?? 0).toStringAsFixed(0),
                    suffix: 'kcal',
                  ),
                ),
              ],
            ),
            const SizedBox(height: IronSpacing.sm),
            Text(
              _today == null
                  ? i18n.t('health_no_data_today')
                  : '${i18n.t('health_last_sync_label')}: '
                      '${_formatDateTime(_today!.syncedAt)}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildRecentList(BuildContext context, AppI18n i18n) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              i18n.t('health_recent_title'),
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: IronSpacing.sm),
            if (_recent.isEmpty)
              Text(
                i18n.t('health_recent_empty'),
                style: Theme.of(context).textTheme.bodySmall,
              )
            else
              ..._recent.map(
                (snapshot) => ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.calendar_today_outlined),
                  title: Text(_formatDay(snapshot.day)),
                  subtitle: Text(
                    '${snapshot.steps} '
                    '${i18n.t('health_steps_label').toLowerCase()} • '
                    '${snapshot.activeEnergyKcal.toStringAsFixed(0)} kcal',
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Future<void> _connect() async {
    final service = ref.read(healthSyncServiceProvider);

    setState(() {
      _isSyncing = true;
      _error = null;
    });

    try {
      final connected = await service.ensureConnected();
      if (!mounted) return;

      setState(() {
        _connected = connected;
        _isSyncing = false;
      });

      if (!connected) {
        _showSnack(AppI18n.of(context).t('health_connect_install_required'));
      } else {
        _showSnack(AppI18n.of(context).t('health_connect_success'));
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isSyncing = false;
        _error = e.toString();
      });
      _showSnack(AppI18n.of(context).t('health_connect_error'));
    }
  }

  Future<void> _syncNow() async {
    final service = ref.read(healthSyncServiceProvider);
    final i18n = AppI18n.of(context);

    setState(() {
      _isSyncing = true;
      _error = null;
    });

    try {
      final connected = _connected || await service.ensureConnected();
      if (!connected) {
        setState(() => _isSyncing = false);
        _showSnack(i18n.t('health_connect_install_required'));
        return;
      }

      final snapshot = await service.syncToday(userId: _currentUserId());
      final recent = await service.recent(userId: _currentUserId());

      if (!mounted) return;
      setState(() {
        _today = snapshot;
        _recent = recent;
        _connected = true;
        _isSyncing = false;
      });

      _showSnack(i18n.t('health_sync_success'));
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isSyncing = false;
        _error = e.toString();
      });
      _showSnack(i18n.t('health_sync_error'));
    }
  }

  String? _currentUserId() {
    final session = ref.read(authSessionProvider);
    if (session == null || session.user.id.isEmpty) return null;
    return session.user.id;
  }

  void _showSnack(String text) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(text)),
    );
  }

  String _formatDay(DateTime day) {
    final dd = day.day.toString().padLeft(2, '0');
    final mm = day.month.toString().padLeft(2, '0');
    return '$dd/$mm/${day.year}';
  }

  String _formatDateTime(DateTime dateTime) {
    final hh = dateTime.hour.toString().padLeft(2, '0');
    final mm = dateTime.minute.toString().padLeft(2, '0');
    return '${_formatDay(dateTime)} $hh:$mm';
  }
}

class _InfoCard extends StatelessWidget {
  const _InfoCard({
    required this.icon,
    required this.title,
    required this.subtitle,
    this.trailing,
    this.footer,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final Widget? trailing;
  final Widget? footer;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(icon),
                const SizedBox(width: IronSpacing.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 4),
                      Text(
                        subtitle,
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
              ],
            ),
            if (trailing != null) ...[
              const SizedBox(height: IronSpacing.md),
              trailing!,
            ],
            if (footer != null) ...[
              const SizedBox(height: IronSpacing.sm),
              footer!,
            ],
          ],
        ),
      ),
    );
  }
}

class _MetricTile extends StatelessWidget {
  const _MetricTile({
    required this.icon,
    required this.label,
    required this.value,
    this.suffix,
  });

  final IconData icon;
  final String label;
  final String value;
  final String? suffix;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: IronColors.orange),
          const SizedBox(height: IronSpacing.xs),
          Text(label, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 2),
          Text(
            suffix == null ? value : '$value $suffix',
            style: Theme.of(context).textTheme.titleMedium,
          ),
        ],
      ),
    );
  }
}
