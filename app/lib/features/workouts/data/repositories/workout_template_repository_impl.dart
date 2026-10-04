import 'package:dartz/dartz.dart';
import 'package:drift/drift.dart';

import '../../../../core/errors/failures.dart';
import '../../../../shared/database/app_database.dart' as db;
import '../../domain/entities/workout_template.dart';
import '../../domain/repositories/workout_template_repository.dart';

/// Fichas de treino no SQLite local.
///
/// Template e seus exercícios são gravados numa transação: uma ficha com a
/// linha-mãe mas sem os exercícios não é um estado que o app saiba exibir.
class WorkoutTemplateRepositoryImpl implements WorkoutTemplateRepository {
  WorkoutTemplateRepositoryImpl(this._db);

  final db.AppDatabase _db;

  static const _localUserId = 'local';

  TemplateExercise _exerciseToDomain(db.WorkoutTemplateExercise row) => TemplateExercise(
        id: row.id,
        templateId: row.templateId,
        exerciseId: row.exerciseId,
        orderIndex: row.orderIndex,
        defaultWeightKg: row.defaultWeightKg,
        defaultReps: row.defaultReps,
        defaultSets: row.defaultSets,
      );

  Future<List<TemplateExercise>> _exercisesOf(String templateId) async {
    final rows = await (_db.select(_db.workoutTemplateExercises)
          ..where((t) => t.templateId.equals(templateId))
          ..orderBy([(t) => OrderingTerm(expression: t.orderIndex)]))
        .get();
    return rows.map(_exerciseToDomain).toList();
  }

  WorkoutTemplate _toDomain(db.WorkoutTemplate row, List<TemplateExercise> exercises) =>
      WorkoutTemplate(
        id: row.id,
        userId: row.userId,
        name: row.name,
        description: row.description,
        exercises: exercises,
        createdAt: row.createdAt,
        updatedAt: row.updatedAt,
      );

  @override
  Future<List<WorkoutTemplate>> getTemplates() async {
    final rows = await (_db.select(_db.workoutTemplates)
          ..orderBy([(t) => OrderingTerm(expression: t.updatedAt, mode: OrderingMode.desc)]))
        .get();

    final templates = <WorkoutTemplate>[];
    for (final row in rows) {
      templates.add(_toDomain(row, await _exercisesOf(row.id)));
    }
    return templates;
  }

  @override
  Future<WorkoutTemplate?> getTemplate(String id) async {
    final row = await (_db.select(_db.workoutTemplates)..where((t) => t.id.equals(id)))
        .getSingleOrNull();
    if (row == null) return null;
    return _toDomain(row, await _exercisesOf(id));
  }

  @override
  Future<Either<Failure, WorkoutTemplate>> createTemplate({
    required String name,
    String? description,
    required List<TemplateExercise> exercises,
  }) async {
    if (name.trim().isEmpty) {
      return const Left(ValidationFailure('A ficha precisa de um nome.'));
    }
    if (exercises.isEmpty) {
      return const Left(ValidationFailure('A ficha precisa de pelo menos um exercício.'));
    }

    try {
      final now = DateTime.now();
      final templateId = 'tpl_${now.microsecondsSinceEpoch}';

      await _db.transaction(() async {
        await _db.into(_db.workoutTemplates).insert(
              db.WorkoutTemplatesCompanion.insert(
                id: templateId,
                userId: _localUserId,
                name: name.trim(),
                description: Value(description),
                exerciseCount: Value(exercises.length),
                createdAt: Value(now),
                updatedAt: Value(now),
              ),
            );
        await _insertExercises(templateId, exercises);
      });

      final created = await getTemplate(templateId);
      if (created == null) {
        return const Left(DatabaseFailure('Ficha não encontrada após a criação.'));
      }
      return Right(created);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao criar a ficha: $e'));
    }
  }

  /// Grava os exercícios reindexando a ordem a partir da posição na lista.
  ///
  /// O `orderIndex` que chega do formulário pode vir com buracos depois de
  /// arrastar e remover itens; reindexar aqui evita que a ficha reapareça fora
  /// de ordem.
  Future<void> _insertExercises(String templateId, List<TemplateExercise> exercises) async {
    for (var index = 0; index < exercises.length; index++) {
      final exercise = exercises[index];
      await _db.into(_db.workoutTemplateExercises).insert(
            db.WorkoutTemplateExercisesCompanion.insert(
              id: 'tplex_${templateId}_$index',
              templateId: templateId,
              exerciseId: exercise.exerciseId,
              orderIndex: index,
              defaultWeightKg: Value(exercise.defaultWeightKg),
              defaultReps: Value(exercise.defaultReps),
              defaultSets: Value(exercise.defaultSets),
            ),
          );
    }
  }

  @override
  Future<Either<Failure, WorkoutTemplate>> updateTemplate(WorkoutTemplate template) async {
    if (template.name.trim().isEmpty) {
      return const Left(ValidationFailure('A ficha precisa de um nome.'));
    }

    try {
      final existing = await (_db.select(_db.workoutTemplates)
            ..where((t) => t.id.equals(template.id)))
          .getSingleOrNull();
      if (existing == null) {
        return const Left(NotFoundFailure('Ficha não encontrada.'));
      }

      await _db.transaction(() async {
        await (_db.update(_db.workoutTemplates)..where((t) => t.id.equals(template.id))).write(
          db.WorkoutTemplatesCompanion(
            name: Value(template.name.trim()),
            description: Value(template.description),
            exerciseCount: Value(template.exercises.length),
            updatedAt: Value(DateTime.now()),
          ),
        );
        // Substituir em bloco é mais simples e mais seguro que reconciliar
        // item a item: a lista costuma ser curta e reordenações tornariam o
        // diff mais caro que a regravação.
        await (_db.delete(_db.workoutTemplateExercises)
              ..where((t) => t.templateId.equals(template.id)))
            .go();
        await _insertExercises(template.id, template.exercises);
      });

      final updated = await getTemplate(template.id);
      if (updated == null) {
        return const Left(DatabaseFailure('Ficha sumiu durante a atualização.'));
      }
      return Right(updated);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao atualizar a ficha: $e'));
    }
  }

  @override
  Future<Either<Failure, void>> deleteTemplate(String id) async {
    try {
      final existing = await (_db.select(_db.workoutTemplates)..where((t) => t.id.equals(id)))
          .getSingleOrNull();
      if (existing == null) {
        return const Left(NotFoundFailure('Ficha não encontrada.'));
      }

      await _db.transaction(() async {
        await (_db.delete(_db.workoutTemplateExercises)
              ..where((t) => t.templateId.equals(id)))
            .go();
        await (_db.delete(_db.workoutTemplates)..where((t) => t.id.equals(id))).go();
      });
      return const Right(null);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao remover a ficha: $e'));
    }
  }

  @override
  Future<int> getTemplateCount() async {
    final rows = await _db.select(_db.workoutTemplates).get();
    return rows.length;
  }
}
