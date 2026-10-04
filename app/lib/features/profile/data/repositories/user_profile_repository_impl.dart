import 'package:dartz/dartz.dart';
import 'package:drift/drift.dart';

import '../../../../core/errors/failures.dart';
import '../../../../shared/database/app_database.dart' as db;
import '../../domain/entities/user_profile.dart';
import '../../domain/repositories/user_profile_repository.dart';

/// Perfil do usuário no SQLite local.
///
/// O app é offline-first e single-user por instalação, então existe no máximo
/// uma linha em `user_profile`. As leituras pegam a primeira linha e as
/// escritas operam sobre ela.
class UserProfileRepositoryImpl implements UserProfileRepository {
  UserProfileRepositoryImpl(this._db);

  final db.AppDatabase _db;

  static const _profileId = 'local_profile';

  UserProfile _toDomain(db.UserProfileData row) => UserProfile(
        id: row.id,
        name: row.name,
        email: row.email,
        avatarUrl: row.avatarUrl,
        weeklyGoal: row.weeklyGoal,
        yearlyGoal: row.yearlyGoal,
        bodyWeightKg: row.bodyWeightKg,
        unitSystem: row.unitSystem,
        isPremium: row.isPremium,
        hasAcceptedDisclaimer: row.hasAcceptedDisclaimer,
        hasSeenOnboarding: row.hasSeenOnboarding,
        createdAt: row.createdAt,
        updatedAt: row.updatedAt,
      );

  Future<db.UserProfileData?> _row() =>
      (_db.select(_db.userProfile)..limit(1)).getSingleOrNull();

  @override
  Future<UserProfile?> getProfile() async {
    final row = await _row();
    return row == null ? null : _toDomain(row);
  }

  @override
  Future<bool> hasProfile() async => (await _row()) != null;

  @override
  Future<Either<Failure, UserProfile>> createProfile({
    required String name,
    required int weeklyGoal,
    required String unitSystem,
    double? bodyWeightKg,
  }) async {
    if (name.trim().isEmpty) {
      return const Left(ValidationFailure('O nome não pode ficar em branco.'));
    }
    if (weeklyGoal < 1 || weeklyGoal > 7) {
      return const Left(ValidationFailure('A meta semanal deve ficar entre 1 e 7 treinos.'));
    }

    try {
      final now = DateTime.now();
      // `insertOnConflictUpdate` mantém a operação idempotente: reexecutar o
      // onboarding não cria um segundo perfil nem falha por chave duplicada.
      await _db.into(_db.userProfile).insertOnConflictUpdate(
            db.UserProfileCompanion.insert(
              id: _profileId,
              name: name.trim(),
              weeklyGoal: Value(weeklyGoal),
              unitSystem: Value(unitSystem),
              bodyWeightKg: Value(bodyWeightKg),
              createdAt: Value(now),
              updatedAt: Value(now),
            ),
          );
      final row = await _row();
      if (row == null) {
        return const Left(DatabaseFailure('Perfil não encontrado após a criação.'));
      }
      return Right(_toDomain(row));
    } catch (e) {
      return Left(DatabaseFailure('Falha ao criar o perfil: $e'));
    }
  }

  @override
  Future<Either<Failure, UserProfile>> updateProfile({
    String? name,
    int? weeklyGoal,
    int? yearlyGoal,
    double? bodyWeightKg,
    String? unitSystem,
    String? email,
    String? avatarUrl,
    bool? isPremium,
  }) async {
    if (name != null && name.trim().isEmpty) {
      return const Left(ValidationFailure('O nome não pode ficar em branco.'));
    }
    if (weeklyGoal != null && (weeklyGoal < 1 || weeklyGoal > 7)) {
      return const Left(ValidationFailure('A meta semanal deve ficar entre 1 e 7 treinos.'));
    }

    try {
      final row = await _row();
      if (row == null) {
        return const Left(NotFoundFailure('Nenhum perfil para atualizar.'));
      }

      await (_db.update(_db.userProfile)..where((t) => t.id.equals(row.id))).write(
        db.UserProfileCompanion(
          name: name == null ? const Value.absent() : Value(name.trim()),
          weeklyGoal: weeklyGoal == null ? const Value.absent() : Value(weeklyGoal),
          yearlyGoal: yearlyGoal == null ? const Value.absent() : Value(yearlyGoal),
          bodyWeightKg: bodyWeightKg == null ? const Value.absent() : Value(bodyWeightKg),
          unitSystem: unitSystem == null ? const Value.absent() : Value(unitSystem),
          email: email == null ? const Value.absent() : Value(email),
          avatarUrl: avatarUrl == null ? const Value.absent() : Value(avatarUrl),
          isPremium: isPremium == null ? const Value.absent() : Value(isPremium),
          updatedAt: Value(DateTime.now()),
        ),
      );

      final updated = await _row();
      if (updated == null) {
        return const Left(DatabaseFailure('Perfil sumiu durante a atualização.'));
      }
      return Right(_toDomain(updated));
    } catch (e) {
      return Left(DatabaseFailure('Falha ao atualizar o perfil: $e'));
    }
  }

  Future<Either<Failure, void>> _setFlag(
    db.UserProfileCompanion companion,
    String action,
  ) async {
    try {
      final row = await _row();
      if (row == null) {
        return Left(NotFoundFailure('Nenhum perfil para $action.'));
      }
      await (_db.update(_db.userProfile)..where((t) => t.id.equals(row.id))).write(companion);
      return const Right(null);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao $action: $e'));
    }
  }

  @override
  Future<Either<Failure, void>> acceptDisclaimer() => _setFlag(
        db.UserProfileCompanion(
          hasAcceptedDisclaimer: const Value(true),
          updatedAt: Value(DateTime.now()),
        ),
        'registrar o aceite do disclaimer',
      );

  @override
  Future<Either<Failure, void>> completeOnboarding() => _setFlag(
        db.UserProfileCompanion(
          hasSeenOnboarding: const Value(true),
          updatedAt: Value(DateTime.now()),
        ),
        'concluir o onboarding',
      );
}
