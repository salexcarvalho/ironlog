import '../../../workouts/domain/entities/exercise.dart';
import '../../../workouts/domain/entities/workout_session.dart';

/// Applies advanced filtering rules for workout history.
class HistoryFilterService {
  static List<WorkoutSession> apply({
    required List<WorkoutSession> sessions,
    required List<Exercise> allExercises,
    String? muscleGroupId,
    String? exerciseId,
    DateTime? from,
    DateTime? to,
  }) {
    var filtered = sessions;
    final exerciseById = {
      for (final exercise in allExercises) exercise.id: exercise,
    };

    if (muscleGroupId != null) {
      filtered = filtered.where((session) {
        return session.exercises.any((sessionExercise) {
          final matchedExercise = exerciseById[sessionExercise.exerciseId];
          return matchedExercise?.muscleGroupId == muscleGroupId;
        });
      }).toList();
    }

    if (exerciseId != null) {
      filtered = filtered.where((session) {
        return session.exercises
            .any((sessionExercise) => sessionExercise.exerciseId == exerciseId);
      }).toList();
    }

    if (from != null) {
      filtered = filtered
          .where((session) => !session.startedAt.isBefore(from))
          .toList();
    }

    if (to != null) {
      final inclusiveEnd = to.add(const Duration(days: 1));
      filtered = filtered
          .where((session) => session.startedAt.isBefore(inclusiveEnd))
          .toList();
    }

    return filtered;
  }
}
