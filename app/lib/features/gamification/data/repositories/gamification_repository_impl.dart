import 'package:dartz/dartz.dart';
import 'package:drift/drift.dart';

import '../../../../core/errors/failures.dart';
import '../../../../shared/database/app_database.dart' as db;
import '../../../workouts/domain/entities/workout_session.dart';
import '../../domain/entities/gamification.dart';
import '../../domain/repositories/gamification_repository.dart';

/// Streak, XP, nível e conquistas no SQLite local.
///
/// As regras seguem SPECS.md §6.2 (UpdateStreak) e §6.4 (CalculateXP). Os
/// limiares de nível vêm de [UserLevel.xpToNextLevel], para que a curva viva
/// num lugar só.
class GamificationRepositoryImpl implements GamificationRepository {
  GamificationRepositoryImpl(this._db);

  final db.AppDatabase _db;

  static const _localUserId = 'local';
  static const _streakId = 'streak_local';
  static const _levelId = 'level_local';

  static DateTime _dateOnly(DateTime value) => DateTime(value.year, value.month, value.day);

  // ── Streak ──

  Streak _streakToDomain(db.Streak row) => Streak(
        id: row.id,
        userId: row.userId,
        currentStreak: row.currentStreak,
        longestStreak: row.longestStreak,
        lastWorkoutDate: row.lastWorkoutDate,
        updatedAt: row.updatedAt,
      );

  @override
  Future<Streak> getStreak() async {
    final row = await (_db.select(_db.streaks)..where((t) => t.id.equals(_streakId)))
        .getSingleOrNull();
    if (row != null) return _streakToDomain(row);

    // Primeira leitura numa instalação nova: materializa a linha para que as
    // escritas seguintes não precisem tratar o caso ausente.
    final now = DateTime.now();
    await _db.into(_db.streaks).insertOnConflictUpdate(
          db.StreaksCompanion.insert(
            id: _streakId,
            userId: _localUserId,
            updatedAt: Value(now),
          ),
        );
    return Streak(id: _streakId, userId: _localUserId, updatedAt: now);
  }

  @override
  Future<Either<Failure, Streak>> updateStreak(DateTime workoutDate) async {
    try {
      final streak = await getStreak();
      final workoutDay = _dateOnly(workoutDate);
      final lastDay = streak.lastWorkoutDate == null ? null : _dateOnly(streak.lastWorkoutDate!);

      // Já contou hoje — SPECS §6.2 trata como "sem mudança".
      if (lastDay != null && lastDay == workoutDay) {
        return Right(streak);
      }

      final int current;
      if (lastDay == null) {
        current = 1;
      } else if (workoutDay.difference(lastDay).inDays == 1) {
        current = streak.currentStreak + 1;
      } else {
        // Houve buraco: a sequência recomeça neste treino.
        current = 1;
      }

      final longest = current > streak.longestStreak ? current : streak.longestStreak;
      final now = DateTime.now();

      await (_db.update(_db.streaks)..where((t) => t.id.equals(_streakId))).write(
        db.StreaksCompanion(
          currentStreak: Value(current),
          longestStreak: Value(longest),
          lastWorkoutDate: Value(workoutDay),
          updatedAt: Value(now),
        ),
      );

      return Right(streak.copyWith(
        currentStreak: current,
        longestStreak: longest,
        lastWorkoutDate: workoutDay,
        updatedAt: now,
      ));
    } catch (e) {
      return Left(DatabaseFailure('Falha ao atualizar a sequência: $e'));
    }
  }

  // ── Nível / XP ──

  UserLevel _levelToDomain(db.UserLevel row) => UserLevel(
        id: row.id,
        userId: row.userId,
        level: row.level,
        xp: row.xp,
        title: row.title,
        updatedAt: row.updatedAt,
      );

  @override
  Future<UserLevel> getUserLevel() async {
    final row = await (_db.select(_db.userLevels)..where((t) => t.id.equals(_levelId)))
        .getSingleOrNull();
    if (row != null) return _levelToDomain(row);

    final now = DateTime.now();
    await _db.into(_db.userLevels).insertOnConflictUpdate(
          db.UserLevelsCompanion.insert(
            id: _levelId,
            userId: _localUserId,
            updatedAt: Value(now),
          ),
        );
    return UserLevel(id: _levelId, userId: _localUserId, updatedAt: now);
  }

  @override
  Future<Either<Failure, int>> addXP(int amount) async {
    if (amount < 0) {
      return const Left(ValidationFailure('XP não pode ser negativo.'));
    }

    try {
      final level = await getUserLevel();
      var xp = level.xp + amount;
      var currentLevel = level.level;

      // Um treino longo com bônus de streak pode valer mais que um nível
      // inteiro, então o laço sobe quantos níveis o XP alcançar.
      var threshold = UserLevel(
        id: level.id,
        userId: level.userId,
        level: currentLevel,
        updatedAt: level.updatedAt,
      ).xpToNextLevel;

      while (xp >= threshold) {
        xp -= threshold;
        currentLevel += 1;
        threshold = UserLevel(
          id: level.id,
          userId: level.userId,
          level: currentLevel,
          updatedAt: level.updatedAt,
        ).xpToNextLevel;
      }

      await (_db.update(_db.userLevels)..where((t) => t.id.equals(_levelId))).write(
        db.UserLevelsCompanion(
          level: Value(currentLevel),
          xp: Value(xp),
          updatedAt: Value(DateTime.now()),
        ),
      );

      return Right(amount);
    } catch (e) {
      return Left(DatabaseFailure('Falha ao registrar XP: $e'));
    }
  }

  /// XP de um treino, conforme SPECS.md §6.4.
  ///
  /// Base 50, bônus por duração e bônus nos marcos de sequência de 7 e 30 dias.
  static int xpForSession(WorkoutSession session, Streak streak) {
    var total = 50;

    final minutes = session.durationMinutes;
    if (minutes != null) {
      if (minutes > 60) {
        total += 25;
      } else if (minutes > 45) {
        total += 10;
      } else if (minutes > 30) {
        total += 5;
      }
    }

    if (streak.currentStreak == 7) {
      total += 100;
    } else if (streak.currentStreak == 30) {
      total += 500;
    }

    return total;
  }

  // ── Conquistas ──

  Achievement _achievementToDomain(db.Achievement row, DateTime? unlockedAt) => Achievement(
        id: row.id,
        code: row.code,
        name: row.name,
        description: row.description,
        iconCode: row.iconCode,
        unlockedAt: unlockedAt,
      );

  Future<Map<String, DateTime>> _unlockedByAchievementId() async {
    final rows = await (_db.select(_db.userAchievements)
          ..where((t) => t.userId.equals(_localUserId)))
        .get();
    return {for (final row in rows) row.achievementId: row.unlockedAt};
  }

  @override
  Future<List<Achievement>> getAllAchievements() async {
    final rows = await _db.select(_db.achievements).get();
    final unlocked = await _unlockedByAchievementId();
    return rows.map((row) => _achievementToDomain(row, unlocked[row.id])).toList();
  }

  @override
  Future<List<Achievement>> getUnlockedAchievements() async {
    final all = await getAllAchievements();
    return all.where((a) => a.isUnlocked).toList();
  }

  @override
  Future<Either<Failure, List<Achievement>>> checkAndUnlockAchievements(
    WorkoutSession session,
  ) async {
    try {
      final stats = await getUserStats();
      final streak = await getStreak();
      final earned = _codesEarned(session: session, stats: stats, streak: streak);

      final all = await getAllAchievements();
      final pending = all
          .where((a) => !a.isUnlocked && earned.contains(a.code))
          .toList();
      if (pending.isEmpty) return const Right([]);

      final now = DateTime.now();
      await _db.batch((batch) {
        for (final achievement in pending) {
          batch.insert(
            _db.userAchievements,
            db.UserAchievementsCompanion.insert(
              id: 'ua_${_localUserId}_${achievement.id}',
              userId: _localUserId,
              achievementId: achievement.id,
              unlockedAt: Value(now),
            ),
            mode: InsertMode.insertOrIgnore,
          );
        }
      });

      return Right(pending.map((a) => Achievement(
            id: a.id,
            code: a.code,
            name: a.name,
            description: a.description,
            iconCode: a.iconCode,
            unlockedAt: now,
          )).toList());
    } catch (e) {
      return Left(DatabaseFailure('Falha ao verificar conquistas: $e'));
    }
  }

  /// Códigos cujas condições o estado atual já satisfaz.
  ///
  /// Cobre as famílias que dão para avaliar com os dados que o app guarda:
  /// contagem de treinos, sequência, volume acumulado e duração da sessão. As
  /// conquistas de horário, sazonais e de PR dependem de dados que ainda não
  /// existem localmente e ficam de fora até haver de onde derivá-las.
  static Set<String> _codesEarned({
    required WorkoutSession session,
    required UserStats stats,
    required Streak streak,
  }) {
    final earned = <String>{};

    // Os números daqui são os das descrições que o usuário lê na tela de
    // conquistas (`AppDatabase._achievementData`). Eram outros, e sempre para
    // baixo: "Guerreiro — complete 500 treinos" saía com 50, "Lenda — sequência
    // de 365 dias" com 100, e as de volume ("levante 500kg em um único treino")
    // liam o volume acumulado da vida inteira, que qualquer pessoa passa em dois
    // treinos. Medalha que chega antes do que promete não premeia nada.
    if (stats.totalWorkouts >= 1) earned.add('first_step');
    if (stats.totalWorkouts >= 100) earned.add('century');
    if (stats.totalWorkouts >= 500) earned.add('warrior');
    if (stats.totalWorkouts >= 1000) earned.add('immortal');

    if (streak.currentStreak >= 7) earned.add('perfect_week');
    if (streak.currentStreak >= 30) earned.add('marathon_streak');
    if (streak.currentStreak >= 90) earned.add('unstoppable');
    if (streak.currentStreak >= 365) earned.add('legend');

    // Volume de **um** treino: é o que as quatro descrições dizem.
    final volumeDoTreino = session.totalVolumeKg;
    if (volumeDoTreino >= 500) earned.add('half_ton');
    if (volumeDoTreino >= 1000) earned.add('one_ton');
    if (volumeDoTreino >= 2000) earned.add('two_tons');
    if (volumeDoTreino >= 5000) earned.add('truck');

    // Esta é a única de volume acumulado, e a descrição diz isso.
    if (stats.totalVolumeKg >= 10000) earned.add('mountain');

    final minutes = session.durationMinutes;
    if (minutes != null) {
      if (minutes >= 90) earned.add('marathon');
      if (minutes > 0 && minutes < 15) earned.add('quickie');
    }

    final distinctExercises = session.exercises.map((e) => e.exerciseId).toSet();
    if (distinctExercises.length >= 20) earned.add('variety_seeker');

    return earned;
  }

  // ── Stats ──

  @override
  Future<UserStats> getUserStats() async {
    final streak = await getStreak();
    final level = await getUserLevel();
    return UserStats(
      totalWorkouts: await _db.countSessionEntries(),
      currentStreak: streak.currentStreak,
      longestStreak: streak.longestStreak,
      totalVolumeKg: await _db.getTotalVolumeAllTime(),
      level: level.level,
      xp: level.xp,
    );
  }
}
