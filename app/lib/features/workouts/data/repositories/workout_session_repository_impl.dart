import 'package:dartz/dartz.dart';
import 'package:drift/drift.dart';

import '../../../../core/errors/failures.dart';
import '../../../../shared/database/app_database.dart' as db;
import '../../domain/entities/workout_session.dart';
import '../../domain/repositories/workout_session_repository.dart';

/// Sessões de treino no SQLite local.
///
/// O volume total é recalculado a partir das séries a cada escrita, em vez de
/// ser incrementado: assim uma correção de carga ou de repetições não deixa o
/// acumulado divergente do que está na tela.
class WorkoutSessionRepositoryImpl implements WorkoutSessionRepository {
  WorkoutSessionRepositoryImpl(this._db);

  final db.AppDatabase _db;

  static const _localUserId = 'local';

  SessionExercise _exerciseToDomain(db.WorkoutSessionExercise row) => SessionExercise(
        id: row.id,
        sessionId: row.sessionId,
        exerciseId: row.exerciseId,
        weightKg: row.weightKg,
        reps: row.reps,
        sets: row.sets,
        orderIndex: row.orderIndex,
        notes: row.notes,
        isCompleted: row.isCompleted,
      );

  Future<List<SessionExercise>> _exercisesOf(String sessionId) async {
    final rows = await (_db.select(_db.workoutSessionExercises)
          ..where((t) => t.sessionId.equals(sessionId))
          ..orderBy([(t) => OrderingTerm(expression: t.orderIndex)]))
        .get();
    return rows.map(_exerciseToDomain).toList();
  }

  WorkoutSession _toDomain(db.WorkoutSession row, List<SessionExercise> exercises) =>
      WorkoutSession(
        id: row.id,
        userId: row.userId,
        templateId: row.templateId,
        name: row.name,
        startedAt: row.startedAt,
        finishedAt: row.finishedAt,
        durationMinutes: row.durationMinutes,
        totalVolumeKg: row.totalVolumeKg,
        exercises: exercises,
        notes: row.notes,
        isSynced: row.isSynced,
      );

  @override
  Future<List<WorkoutSession>> getHistory({
    DateTime? from,
    DateTime? to,
    int? limit,
  }) async {
    final query = _db.select(_db.workoutSessions)
      ..orderBy([(t) => OrderingTerm(expression: t.startedAt, mode: OrderingMode.desc)]);

    if (from != null) {
      query.where((t) => t.startedAt.isBiggerOrEqualValue(from));
    }
    if (to != null) {
      query.where((t) => t.startedAt.isSmallerOrEqualValue(to));
    }
    if (limit != null && limit > 0) {
      query.limit(limit);
    }

    final rows = await query.get();
    final sessions = <WorkoutSession>[];
    for (final row in rows) {
      sessions.add(_toDomain(row, await _exercisesOf(row.id)));
    }
    return sessions;
  }

  @override
  Future<WorkoutSession?> getSession(String id) async {
    final row = await (_db.select(_db.workoutSessions)..where((t) => t.id.equals(id)))
        .getSingleOrNull();
    if (row == null) return null;
    return _toDomain(row, await _exercisesOf(id));
  }

  static double _volumeOf(Iterable<SessionExercise> exercises) =>
      exercises.fold<double>(0, (sum, e) => sum + e.volume);

  @override
  Future<Either<Failure, WorkoutSession>> createSession({
    required String name,
    String? templateId,
    required List<SessionExercise> exercises,
  }) async {
    if (name.trim().isEmpty) {
      return const Left(ValidationFailure('O treino precisa de um nome.'));
    }

    try {
      final now = DateTime.now();
      final sessionId = 'ws_${now.microsecondsSinceEpoch}';

      await _db.transaction(() async {
        await _db.into(_db.workoutSessions).insert(
              db.WorkoutSessionsCompanion.insert(
                id: sessionId,
                userId: _localUserId,
                templateId: Value(templateId),
                name: name.trim(),
                startedAt: now,
                totalVolumeKg: Value(_volumeOf(exercises)),
              ),
            );

        for (var index = 0; index < exercises.length; index++) {
          final exercise = exercises[index];
          await _db.into(_db.workoutSessionExercises).insert(
                db.WorkoutSessionExercisesCompanion.insert(
                  id: 'wse_${sessionId}_$index',
                  sessionId: sessionId,
                  exerciseId: exercise.exerciseId,
                  orderIndex: index,
                  weightKg: Value(exercise.weightKg),
                  reps: Value(exercise.reps),
                  sets: Value(exercise.sets),
                  notes: Value(exercise.notes),
                  isCompleted: Value(exercise.isCompleted),
                ),
              );
        }
      });

      final created = await getSession(sessionId);
      if (created == null) {
        return const Left(DatabaseFailure('Treino não encontrado após a criação.'));
      }
      return Right(created);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao criar o treino: $e'));
    }
  }

  @override
  Future<Either<Failure, WorkoutSession>> updateSessionExercise(
    String sessionId,
    SessionExercise exercise,
  ) async {
    try {
      final session = await getSession(sessionId);
      if (session == null) {
        return const Left(NotFoundFailure('Treino não encontrado.'));
      }

      await _db.transaction(() async {
        await _db.into(_db.workoutSessionExercises).insertOnConflictUpdate(
              db.WorkoutSessionExercisesCompanion.insert(
                id: exercise.id,
                sessionId: sessionId,
                exerciseId: exercise.exerciseId,
                orderIndex: exercise.orderIndex,
                weightKg: Value(exercise.weightKg),
                reps: Value(exercise.reps),
                sets: Value(exercise.sets),
                notes: Value(exercise.notes),
                isCompleted: Value(exercise.isCompleted),
              ),
            );

        final updatedExercises = await _exercisesOf(sessionId);
        await (_db.update(_db.workoutSessions)..where((t) => t.id.equals(sessionId))).write(
          db.WorkoutSessionsCompanion(
            totalVolumeKg: Value(_volumeOf(updatedExercises)),
            isSynced: const Value(false),
          ),
        );
      });

      final updated = await getSession(sessionId);
      if (updated == null) {
        return const Left(DatabaseFailure('Treino sumiu durante a atualização.'));
      }
      return Right(updated);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao atualizar a série: $e'));
    }
  }

  @override
  Future<Either<Failure, WorkoutSession>> finishSession(String id) async {
    try {
      final session = await getSession(id);
      if (session == null) {
        return const Left(NotFoundFailure('Treino não encontrado.'));
      }
      if (session.finishedAt != null) {
        // Encerrar duas vezes reescreveria a duração com um valor maior; o
        // treino já fechado é devolvido como está.
        return Right(session);
      }

      final finishedAt = DateTime.now();
      final duration = finishedAt.difference(session.startedAt).inMinutes;

      await (_db.update(_db.workoutSessions)..where((t) => t.id.equals(id))).write(
        db.WorkoutSessionsCompanion(
          finishedAt: Value(finishedAt),
          durationMinutes: Value(duration),
          totalVolumeKg: Value(_volumeOf(session.exercises)),
          isSynced: const Value(false),
        ),
      );

      final finished = await getSession(id);
      if (finished == null) {
        return const Left(DatabaseFailure('Treino sumiu ao ser encerrado.'));
      }
      return Right(finished);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao encerrar o treino: $e'));
    }
  }

  @override
  Future<Either<Failure, void>> deleteSession(String id) async {
    try {
      final existing = await (_db.select(_db.workoutSessions)..where((t) => t.id.equals(id)))
          .getSingleOrNull();
      if (existing == null) {
        return const Left(NotFoundFailure('Treino não encontrado.'));
      }

      await _db.transaction(() async {
        await (_db.delete(_db.workoutSessionExercises)
              ..where((t) => t.sessionId.equals(id)))
            .go();
        await (_db.delete(_db.workoutSessions)..where((t) => t.id.equals(id))).go();
      });
      return const Right(null);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao remover o treino: $e'));
    }
  }

  @override
  Future<int> getTotalSessionCount() => _db.countSessionEntries();

  @override
  Future<double> getTotalVolumeAllTime() => _db.getTotalVolumeAllTime();
}
