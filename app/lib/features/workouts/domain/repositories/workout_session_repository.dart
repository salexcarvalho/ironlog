import 'package:dartz/dartz.dart';

import '../../../../core/errors/failures.dart';
import '../entities/workout_session.dart';

/// Repository interface for workout session operations.
abstract class WorkoutSessionRepository {
  Future<List<WorkoutSession>> getHistory({
    DateTime? from,
    DateTime? to,
    int? limit,
  });
  Future<WorkoutSession?> getSession(String id);
  Future<Either<Failure, WorkoutSession>> createSession({
    required String name,
    String? templateId,
    required List<SessionExercise> exercises,
  });
  Future<Either<Failure, WorkoutSession>> updateSessionExercise(
    String sessionId,
    SessionExercise exercise,
  );
  Future<Either<Failure, WorkoutSession>> finishSession(String id);
  Future<Either<Failure, void>> deleteSession(String id);
  Future<int> getTotalSessionCount();
  Future<double> getTotalVolumeAllTime();
}
