import 'package:dartz/dartz.dart';
import 'package:drift/drift.dart';

import '../../shared/database/app_database.dart' as db;
import '../errors/failures.dart';
import 'cloud_sync_service.dart';

class CloudRestoreResult {
  final int restoredSessions;
  final int restoredTemplates;

  const CloudRestoreResult({
    required this.restoredSessions,
    required this.restoredTemplates,
  });
}

class CloudRestoreService {
  final db.AppDatabase _db;

  const CloudRestoreService(this._db);

  Future<Either<Failure, CloudRestoreResult>> restoreFromCloud({
    required String userId,
  }) async {
    final pullResult = await CloudSyncService().pull();
    if (pullResult.isLeft()) {
      return pullResult.fold((failure) => Left(failure), (_) {
        return const Left(DatabaseFailure('Failed to pull cloud data'));
      });
    }

    final data = pullResult.getOrElse(() => const <String, dynamic>{});
    final sessionsRaw = data['workout_sessions'];
    final templatesRaw = data['workout_templates'];

    final sessions = sessionsRaw is List ? sessionsRaw : const [];
    final templates = templatesRaw is List ? templatesRaw : const [];

    try {
      await _db.transaction(() async {
        for (final raw in sessions) {
          if (raw is! Map<String, dynamic>) continue;
          await _upsertSession(raw, userId);
        }

        for (final raw in templates) {
          if (raw is! Map<String, dynamic>) continue;
          await _upsertTemplate(raw, userId);
        }
      });

      return Right(
        CloudRestoreResult(
          restoredSessions: sessions.length,
          restoredTemplates: templates.length,
        ),
      );
    } catch (e) {
      return Left(DatabaseFailure('Cloud restore failed: $e'));
    }
  }

  Future<void> _upsertSession(Map<String, dynamic> row, String userId) async {
    final sessionId = (row['id'] ?? '').toString();
    if (sessionId.isEmpty) return;

    final startedAt = _parseDateTime(row['started_at']) ?? DateTime.now();
    final finishedAt = _parseDateTime(row['finished_at']);
    final exercisesRaw = row['exercises'];
    final exercises = exercisesRaw is List ? exercisesRaw : const [];

    await _db.into(_db.workoutSessions).insertOnConflictUpdate(
          db.WorkoutSessionsCompanion(
            id: Value(sessionId),
            userId: Value(userId),
            templateId: Value(_asNullableString(row['template_id'])),
            name: Value(_asString(row['name'], fallback: 'Treino')),
            startedAt: Value(startedAt),
            finishedAt: Value(finishedAt),
            durationMinutes: Value(_asNullableInt(row['duration_minutes'])),
            totalVolumeKg: Value(_asDouble(row['total_volume_kg'], fallback: 0)),
            notes: Value(_asNullableString(row['notes'])),
            isSynced: const Value(true),
          ),
        );

    await (_db.delete(_db.workoutSessionExercises)
          ..where((t) => t.sessionId.equals(sessionId)))
        .go();

    var index = 0;
    for (final exRaw in exercises) {
      if (exRaw is! Map<String, dynamic>) continue;
      final exerciseId = _asString(exRaw['exercise_id']);
      if (exerciseId.isEmpty) continue;
      final exerciseRowId = _asString(
        exRaw['id'],
        fallback: '${sessionId}_ex_$index',
      );

      await _db.into(_db.workoutSessionExercises).insert(
            db.WorkoutSessionExercisesCompanion.insert(
              id: exerciseRowId,
              sessionId: sessionId,
              exerciseId: exerciseId,
              orderIndex: _asInt(exRaw['order_index'], fallback: index),
              weightKg: Value(_asNullableDouble(exRaw['weight_kg'])),
              reps: Value(_asNullableInt(exRaw['reps'])),
              sets: Value(_asNullableInt(exRaw['sets'])),
              notes: Value(_asNullableString(exRaw['notes'])),
              isCompleted: Value(_asBool(exRaw['is_completed'], fallback: true)),
            ),
          );
      index++;
    }
  }

  Future<void> _upsertTemplate(Map<String, dynamic> row, String userId) async {
    final templateId = (row['id'] ?? '').toString();
    if (templateId.isEmpty) return;

    final exercisesRaw = row['exercises'];
    final exercises = exercisesRaw is List ? exercisesRaw : const [];
    final now = DateTime.now();

    await _db.into(_db.workoutTemplates).insertOnConflictUpdate(
          db.WorkoutTemplatesCompanion(
            id: Value(templateId),
            userId: Value(userId),
            name: Value(_asString(row['name'], fallback: 'Template')),
            description: Value(_asNullableString(row['description'])),
            exerciseCount: Value(exercises.length),
            createdAt: Value(_parseDateTime(row['created_at']) ?? now),
            updatedAt: Value(_parseDateTime(row['updated_at']) ?? now),
          ),
        );

    await (_db.delete(_db.workoutTemplateExercises)
          ..where((t) => t.templateId.equals(templateId)))
        .go();

    var index = 0;
    for (final exRaw in exercises) {
      if (exRaw is! Map<String, dynamic>) continue;
      final exerciseId = _asString(exRaw['exercise_id']);
      if (exerciseId.isEmpty) continue;
      final rowId = _asString(
        exRaw['id'],
        fallback: '${templateId}_ex_$index',
      );

      await _db.into(_db.workoutTemplateExercises).insert(
            db.WorkoutTemplateExercisesCompanion.insert(
              id: rowId,
              templateId: templateId,
              exerciseId: exerciseId,
              orderIndex: _asInt(exRaw['order_index'], fallback: index),
              defaultWeightKg: Value(_asNullableDouble(exRaw['default_weight_kg'])),
              defaultReps: Value(_asNullableInt(exRaw['default_reps'])),
              defaultSets: Value(_asNullableInt(exRaw['default_sets'])),
            ),
          );
      index++;
    }
  }

  DateTime? _parseDateTime(Object? value) {
    if (value is! String || value.isEmpty) return null;
    return DateTime.tryParse(value);
  }

  String _asString(Object? value, {String fallback = ''}) {
    if (value == null) return fallback;
    final text = value.toString();
    return text.isEmpty ? fallback : text;
  }

  String? _asNullableString(Object? value) {
    final text = _asString(value);
    return text.isEmpty ? null : text;
  }

  int _asInt(Object? value, {required int fallback}) {
    if (value is int) return value;
    if (value is num) return value.toInt();
    if (value is String) return int.tryParse(value) ?? fallback;
    return fallback;
  }

  int? _asNullableInt(Object? value) {
    if (value == null) return null;
    if (value is int) return value;
    if (value is num) return value.toInt();
    if (value is String) return int.tryParse(value);
    return null;
  }

  double _asDouble(Object? value, {required double fallback}) {
    if (value is double) return value;
    if (value is num) return value.toDouble();
    if (value is String) return double.tryParse(value) ?? fallback;
    return fallback;
  }

  double? _asNullableDouble(Object? value) {
    if (value == null) return null;
    if (value is double) return value;
    if (value is num) return value.toDouble();
    if (value is String) return double.tryParse(value);
    return null;
  }

  bool _asBool(Object? value, {required bool fallback}) {
    if (value is bool) return value;
    if (value is String) {
      final normalized = value.trim().toLowerCase();
      if (normalized == 'true' || normalized == '1') return true;
      if (normalized == 'false' || normalized == '0') return false;
    }
    if (value is num) return value != 0;
    return fallback;
  }
}
