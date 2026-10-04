import 'dart:io';

import 'package:health/health.dart';

import '../../shared/database/app_database.dart';

class HealthDailySnapshot {

  const HealthDailySnapshot({
    required this.day,
    required this.steps,
    required this.activeEnergyKcal,
    required this.source,
    required this.syncedAt,
  });

  factory HealthDailySnapshot.fromRow(HealthDailyMetric row) {
    return HealthDailySnapshot(
      day: row.dateDay,
      steps: row.steps,
      activeEnergyKcal: row.activeEnergyKcal,
      source: row.source,
      syncedAt: row.syncedAt,
    );
  }
  final DateTime day;
  final int steps;
  final double activeEnergyKcal;
  final String source;
  final DateTime syncedAt;
}

class HealthSyncService {
  HealthSyncService(this._db, {Health? health}) : _health = health ?? Health();

  final AppDatabase _db;
  final Health _health;

  static const _types = <HealthDataType>[
    HealthDataType.STEPS,
    HealthDataType.ACTIVE_ENERGY_BURNED,
  ];

  static const _permissions = <HealthDataAccess>[
    HealthDataAccess.READ,
    HealthDataAccess.READ,
  ];

  Future<bool> ensureConnected() async {
    await _health.configure();

    if (Platform.isAndroid) {
      final available = await _health.isHealthConnectAvailable();
      if (!available) {
        await _health.installHealthConnect();
        return false;
      }
    }

    final hasPermissions =
        await _health.hasPermissions(_types, permissions: _permissions);
    if (hasPermissions == true) {
      return true;
    }

    return _health.requestAuthorization(
      _types,
      permissions: _permissions,
    );
  }

  Future<HealthDailySnapshot> syncToday({String? userId}) async {
    final now = DateTime.now();
    final day = DateTime(now.year, now.month, now.day);

    final steps = await _health.getTotalStepsInInterval(day, now) ?? 0;

    final energyPoints = await _health.getHealthDataFromTypes(
      types: const [HealthDataType.ACTIVE_ENERGY_BURNED],
      startTime: day,
      endTime: now,
    );

    var activeEnergyKcal = 0.0;
    for (final point in energyPoints) {
      final value = point.value;
      if (value is NumericHealthValue) {
        activeEnergyKcal += value.numericValue.toDouble();
      }
    }

    final source = Platform.isIOS ? 'apple_health' : 'google_health_connect';

    await _db.upsertHealthDailyMetric(
      date: day,
      steps: steps,
      activeEnergyKcal: activeEnergyKcal,
      source: source,
      userId: userId,
    );

    final stored = await _db.getHealthDailyMetric(date: day, userId: userId);
    if (stored != null) {
      return HealthDailySnapshot.fromRow(stored);
    }

    return HealthDailySnapshot(
      day: day,
      steps: steps,
      activeEnergyKcal: activeEnergyKcal,
      source: source,
      syncedAt: now,
    );
  }

  Future<HealthDailySnapshot?> loadToday({String? userId}) async {
    final row = await _db.getHealthDailyMetric(
      date: DateTime.now(),
      userId: userId,
    );
    if (row == null) return null;
    return HealthDailySnapshot.fromRow(row);
  }

  Future<List<HealthDailySnapshot>> recent({
    int limit = 7,
    String? userId,
  }) async {
    final rows =
        await _db.getRecentHealthDailyMetrics(limit: limit, userId: userId);
    return rows.map(HealthDailySnapshot.fromRow).toList();
  }
}
