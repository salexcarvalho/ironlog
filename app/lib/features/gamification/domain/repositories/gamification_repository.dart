import 'package:dartz/dartz.dart';

import '../../../../core/errors/failures.dart';
import '../../../workouts/domain/entities/workout_session.dart';
import '../entities/gamification.dart';

/// Repository interface for gamification operations.
abstract class GamificationRepository {
  // Streak
  Future<Streak> getStreak();
  Future<Either<Failure, Streak>> updateStreak(DateTime workoutDate);

  // Level / XP
  Future<UserLevel> getUserLevel();
  Future<Either<Failure, int>> addXP(int amount);

  // Achievements
  Future<List<Achievement>> getAllAchievements();
  Future<List<Achievement>> getUnlockedAchievements();
  Future<Either<Failure, List<Achievement>>> checkAndUnlockAchievements(
    WorkoutSession session,
  );

  // Stats
  Future<UserStats> getUserStats();
}

/// Aggregated user stats for gamification.
class UserStats {
  final int totalWorkouts;
  final int currentStreak;
  final int longestStreak;
  final double totalVolumeKg;
  final int level;
  final int xp;

  const UserStats({
    required this.totalWorkouts,
    required this.currentStreak,
    required this.longestStreak,
    required this.totalVolumeKg,
    required this.level,
    required this.xp,
  });
}
