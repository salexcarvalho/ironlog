import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/evolution/domain/services/ai_progression_service.dart';
import 'package:ironlog/features/gamification/domain/entities/gamification.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_session.dart';


void main() {
  group('AiProgressionService plateau detection', () {
    const service = AiProgressionService();
    final reference = DateTime(2026, 4, 8, 12, 0);
    final streak = Streak(
      id: 'streak_1',
      userId: 'user_1',
      currentStreak: 10,
      longestStreak: 12,
      updatedAt: reference,
    );
    final level = UserLevel(
      id: 'lvl_1',
      userId: 'user_1',
      level: 5,
      xp: 80,
      updatedAt: reference,
    );

    test('adds plateau_detected suggestion when strength load is flat', () {
      final sessions = [
        _session(reference.subtract(const Duration(days: 35)), 60),
        _session(reference.subtract(const Duration(days: 28)), 60),
        _session(reference.subtract(const Duration(days: 14)), 60),
        _session(reference.subtract(const Duration(days: 7)), 60),
      ];

      final suggestions = service.generate(
        sessions: sessions,
        weeklyGoal: 2,
        streak: streak,
        level: level,
        now: reference,
      );

      expect(
        suggestions.any((s) => s.code == 'plateau_detected'),
        isTrue,
      );
    });

    test('does not add plateau_detected when progression is clear', () {
      final sessions = [
        _session(reference.subtract(const Duration(days: 35)), 50),
        _session(reference.subtract(const Duration(days: 28)), 55),
        _session(reference.subtract(const Duration(days: 14)), 60),
        _session(reference.subtract(const Duration(days: 7)), 65),
      ];

      final suggestions = service.generate(
        sessions: sessions,
        weeklyGoal: 2,
        streak: streak,
        level: level,
        now: reference,
      );

      expect(
        suggestions.any((s) => s.code == 'plateau_detected'),
        isFalse,
      );
    });
  });
}

WorkoutSession _session(DateTime startedAt, double weightKg) {
  return WorkoutSession(
    id: 'ws_${startedAt.millisecondsSinceEpoch}',
    userId: 'user_1',
    name: 'Upper A',
    startedAt: startedAt,
    exercises: [
      SessionExercise(
        id: 'wse_${startedAt.millisecondsSinceEpoch}',
        sessionId: 'ws_${startedAt.millisecondsSinceEpoch}',
        exerciseId: 'ex_bench_barbell',
        weightKg: weightKg,
        reps: 10,
        sets: 3,
        orderIndex: 0,
      ),
    ],
    totalVolumeKg: weightKg * 30,
  );
}
