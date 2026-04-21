import 'package:dartz/dartz.dart';

import '../../../../core/errors/failures.dart';
import '../entities/workout_template.dart';

/// Repository interface for workout template operations.
abstract class WorkoutTemplateRepository {
  Future<List<WorkoutTemplate>> getTemplates();
  Future<WorkoutTemplate?> getTemplate(String id);
  Future<Either<Failure, WorkoutTemplate>> createTemplate({
    required String name,
    String? description,
    required List<TemplateExercise> exercises,
  });
  Future<Either<Failure, WorkoutTemplate>> updateTemplate(WorkoutTemplate template);
  Future<Either<Failure, void>> deleteTemplate(String id);
  Future<int> getTemplateCount();
}
