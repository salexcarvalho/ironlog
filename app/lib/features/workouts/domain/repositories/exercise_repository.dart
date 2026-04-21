import 'package:dartz/dartz.dart';

import '../../../../core/errors/failures.dart';
import '../entities/exercise.dart';

/// Repository interface for exercise library operations.
abstract class ExerciseRepository {
  Future<List<MuscleGroup>> getMuscleGroups();
  Future<List<Exercise>> getAllExercises();
  Future<List<Exercise>> getExercisesByMuscleGroup(String muscleGroupId);
  Future<List<Exercise>> searchExercises(String query);
  Future<Exercise?> getExerciseById(String id);
  Future<Either<Failure, Exercise>> createCustomExercise({
    required String name,
    String? muscleGroupId,
    String modality = 'strength',
    String trackingType = 'strength',
    String? imageAsset,
  });
  Future<Either<Failure, Exercise>> updateCustomExercise({
    required String id,
    required String name,
    String? muscleGroupId,
    String modality = 'strength',
    String trackingType = 'strength',
    String? imageAsset,
  });
  Future<Either<Failure, void>> deleteCustomExercise(String id);
  Future<bool> isSeeded();
}
