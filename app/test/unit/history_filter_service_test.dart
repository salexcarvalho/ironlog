import 'package:flutter_test/flutter_test.dart';

import 'package:ironlog/features/history/domain/services/history_filter_service.dart';
import 'package:ironlog/features/workouts/domain/entities/exercise.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_session.dart';

void main() {
  group('HistoryFilterService', () {
    final exercises = [
      Exercise(
        id: 'ex_bench',
        name: 'Supino',
        muscleGroupId: 'mg_chest',
        createdAt: DateTime(2026),
      ),
      Exercise(
        id: 'ex_row',
        name: 'Remada',
        muscleGroupId: 'mg_back',
        createdAt: DateTime(2026),
      ),
    ];

    final sessions = [
      WorkoutSession(
        id: 'ws_1',
        userId: 'local',
        name: 'Treino Peito',
        startedAt: DateTime(2026, 4, 1, 10),
        exercises: [
          const SessionExercise(
            id: 'se_1',
            sessionId: 'ws_1',
            exerciseId: 'ex_bench',
            orderIndex: 0,
          ),
        ],
      ),
      WorkoutSession(
        id: 'ws_2',
        userId: 'local',
        name: 'Treino Costas',
        startedAt: DateTime(2026, 4, 5, 18),
        exercises: [
          const SessionExercise(
            id: 'se_2',
            sessionId: 'ws_2',
            exerciseId: 'ex_row',
            orderIndex: 0,
          ),
        ],
      ),
    ];

    test('filters by muscle group', () {
      final result = HistoryFilterService.apply(
        sessions: sessions,
        allExercises: exercises,
        muscleGroupId: 'mg_chest',
      );

      expect(result.length, 1);
      expect(result.first.id, 'ws_1');
    });

    test('filters by exercise id', () {
      final result = HistoryFilterService.apply(
        sessions: sessions,
        allExercises: exercises,
        exerciseId: 'ex_row',
      );

      expect(result.length, 1);
      expect(result.first.id, 'ws_2');
    });

    test('filters by inclusive date range (end date includes full day)', () {
      final result = HistoryFilterService.apply(
        sessions: sessions,
        allExercises: exercises,
        from: DateTime(2026, 4),
        to: DateTime(2026, 4),
      );

      expect(result.length, 1);
      expect(result.first.id, 'ws_1');
    });
  });
}
