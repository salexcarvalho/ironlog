import 'package:flutter_test/flutter_test.dart';

import 'package:ironlog/core/services/workout_share_service.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_session.dart';

void main() {
  group('WorkoutShareService', () {
    test('formatWorkoutForShare includes key session details', () {
      final session = WorkoutSession(
        id: 'ws_1',
        userId: 'local',
        name: 'Treino A',
        startedAt: DateTime(2026, 4, 7, 10),
        durationMinutes: 60,
        totalVolumeKg: 1500,
        exercises: [
          const SessionExercise(
            id: 'se_1',
            sessionId: 'ws_1',
            exerciseId: 'ex_1',
            weightKg: 50,
            reps: 10,
            sets: 3,
            orderIndex: 0,
          ),
        ],
      );

      final text = WorkoutShareService.formatWorkoutForShare(session);

      expect(text, contains('Treino A'));
      expect(text, contains('60 min'));
      expect(text, contains('1 exercícios'));
      expect(text, contains('1.5t volume total'));
      expect(text, contains('3×10 @ 50.0kg'));
    });
  });
}
