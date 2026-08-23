import 'package:dartz/dartz.dart';
import 'package:drift/drift.dart';

import '../../../../core/errors/failures.dart';
import '../../../../shared/database/app_database.dart' as db;
import '../../domain/entities/exercise.dart';
import '../../domain/repositories/exercise_repository.dart';

/// Biblioteca de exercícios no SQLite local.
///
/// Convive com dois tipos de linha: os exercícios padrão, que vêm do seed e
/// não podem ser editados nem apagados pelo usuário, e os customizados, que o
/// usuário cria. Toda escrita aqui recusa tocar num exercício padrão.
class ExerciseRepositoryImpl implements ExerciseRepository {
  ExerciseRepositoryImpl(this._db);

  final db.AppDatabase _db;

  Exercise _toDomain(db.Exercise row) => Exercise(
        id: row.id,
        name: row.name,
        muscleGroupId: row.muscleGroupId,
        modality: row.modality,
        trackingType: row.trackingType,
        imageAsset: row.imageAsset,
        isCustom: row.isCustom,
        userId: row.userId,
        createdAt: row.createdAt,
      );

  MuscleGroup _groupToDomain(db.MuscleGroup row) => MuscleGroup(
        id: row.id,
        name: row.name,
        colorHex: row.colorHex,
      );

  @override
  Future<List<MuscleGroup>> getMuscleGroups() async {
    final rows = await _db.select(_db.muscleGroups).get();
    return rows.map(_groupToDomain).toList();
  }

  @override
  Future<List<Exercise>> getAllExercises() async {
    final rows = await (_db.select(_db.exercises)
          ..orderBy([(t) => OrderingTerm(expression: t.name)]))
        .get();
    return rows.map(_toDomain).toList();
  }

  @override
  Future<List<Exercise>> getExercisesByMuscleGroup(String muscleGroupId) async {
    final rows = await (_db.select(_db.exercises)
          ..where((t) => t.muscleGroupId.equals(muscleGroupId))
          ..orderBy([(t) => OrderingTerm(expression: t.name)]))
        .get();
    return rows.map(_toDomain).toList();
  }

  @override
  Future<List<Exercise>> searchExercises(String query) async {
    final term = query.trim();
    if (term.isEmpty) return getAllExercises();

    // `like` no SQLite é case-insensitive para ASCII, mas não para acentos —
    // e o catálogo é em português. Filtrar em memória sobre uma biblioteca de
    // ~100 itens custa menos que manter uma coluna normalizada só para isso.
    final rows = await _db.select(_db.exercises).get();
    final needle = _normalize(term);
    return rows
        .where((row) => _normalize(row.name).contains(needle))
        .map(_toDomain)
        .toList()
      ..sort((a, b) => a.name.compareTo(b.name));
  }

  static const _accented = 'áàâãäéèêëíìîïóòôõöúùûüçñ';
  static const _plain = 'aaaaaeeeeiiiiooooouuuucn';

  static String _normalize(String value) {
    final buffer = StringBuffer();
    for (final rune in value.toLowerCase().runes) {
      final char = String.fromCharCode(rune);
      final index = _accented.indexOf(char);
      buffer.write(index >= 0 ? _plain[index] : char);
    }
    return buffer.toString();
  }

  @override
  Future<Exercise?> getExerciseById(String id) async {
    final row = await (_db.select(_db.exercises)..where((t) => t.id.equals(id)))
        .getSingleOrNull();
    return row == null ? null : _toDomain(row);
  }

  @override
  Future<Either<Failure, Exercise>> createCustomExercise({
    required String name,
    String? muscleGroupId,
    String modality = 'strength',
    String trackingType = 'strength',
    String? imageAsset,
  }) async {
    if (name.trim().isEmpty) {
      return const Left(ValidationFailure('O nome do exercício não pode ficar em branco.'));
    }

    try {
      final id = 'ex_custom_${DateTime.now().microsecondsSinceEpoch}';
      final companion = db.ExercisesCompanion.insert(
        id: id,
        name: name.trim(),
        muscleGroupId: Value(muscleGroupId),
        modality: Value(modality),
        trackingType: Value(trackingType),
        imageAsset: Value(imageAsset),
        isCustom: const Value(true),
        createdAt: Value(DateTime.now()),
      );
      await _db.into(_db.exercises).insert(companion);

      final created = await getExerciseById(id);
      if (created == null) {
        return const Left(DatabaseFailure('Exercício não encontrado após a criação.'));
      }
      return Right(created);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao criar o exercício: $e'));
    }
  }

  @override
  Future<Either<Failure, Exercise>> updateCustomExercise({
    required String id,
    required String name,
    String? muscleGroupId,
    String modality = 'strength',
    String trackingType = 'strength',
    String? imageAsset,
  }) async {
    if (name.trim().isEmpty) {
      return const Left(ValidationFailure('O nome do exercício não pode ficar em branco.'));
    }

    try {
      final existing = await getExerciseById(id);
      if (existing == null) {
        return const Left(NotFoundFailure('Exercício não encontrado.'));
      }
      if (!existing.isCustom) {
        return const Left(
          ValidationFailure('Exercícios da biblioteca padrão não podem ser editados.'),
        );
      }

      await (_db.update(_db.exercises)..where((t) => t.id.equals(id))).write(
        db.ExercisesCompanion(
          name: Value(name.trim()),
          muscleGroupId: Value(muscleGroupId),
          modality: Value(modality),
          trackingType: Value(trackingType),
          imageAsset: Value(imageAsset),
        ),
      );

      final updated = await getExerciseById(id);
      if (updated == null) {
        return const Left(DatabaseFailure('Exercício sumiu durante a atualização.'));
      }
      return Right(updated);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao atualizar o exercício: $e'));
    }
  }

  @override
  Future<Either<Failure, void>> deleteCustomExercise(String id) async {
    try {
      final existing = await getExerciseById(id);
      if (existing == null) {
        return const Left(NotFoundFailure('Exercício não encontrado.'));
      }
      if (!existing.isCustom) {
        return const Left(
          ValidationFailure('Exercícios da biblioteca padrão não podem ser removidos.'),
        );
      }

      await (_db.delete(_db.exercises)..where((t) => t.id.equals(id))).go();
      return const Right(null);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao remover o exercício: $e'));
    }
  }

  @override
  Future<bool> isSeeded() async => (await _db.countExerciseEntries()) > 0;
}
