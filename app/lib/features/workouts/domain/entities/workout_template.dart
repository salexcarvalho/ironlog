/// Pure domain entity — a workout template.
class WorkoutTemplate {
  final String id;
  final String userId;
  final String name;
  final String? description;
  final List<TemplateExercise> exercises;
  final DateTime createdAt;
  final DateTime updatedAt;

  const WorkoutTemplate({
    required this.id,
    required this.userId,
    required this.name,
    this.description,
    this.exercises = const [],
    required this.createdAt,
    required this.updatedAt,
  });

  int get exerciseCount => exercises.length;

  WorkoutTemplate copyWith({
    String? id,
    String? userId,
    String? name,
    String? description,
    List<TemplateExercise>? exercises,
    DateTime? createdAt,
    DateTime? updatedAt,
  }) {
    return WorkoutTemplate(
      id: id ?? this.id,
      userId: userId ?? this.userId,
      name: name ?? this.name,
      description: description ?? this.description,
      exercises: exercises ?? this.exercises,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
    );
  }
}

/// A single exercise within a template.
class TemplateExercise {
  final String id;
  final String templateId;
  final String exerciseId;
  final int orderIndex;
  final double? defaultWeightKg;
  final int? defaultReps;
  final int? defaultSets;

  const TemplateExercise({
    required this.id,
    required this.templateId,
    required this.exerciseId,
    required this.orderIndex,
    this.defaultWeightKg,
    this.defaultReps,
    this.defaultSets,
  });

  TemplateExercise copyWith({
    String? id,
    String? templateId,
    String? exerciseId,
    int? orderIndex,
    double? defaultWeightKg,
    int? defaultReps,
    int? defaultSets,
  }) {
    return TemplateExercise(
      id: id ?? this.id,
      templateId: templateId ?? this.templateId,
      exerciseId: exerciseId ?? this.exerciseId,
      orderIndex: orderIndex ?? this.orderIndex,
      defaultWeightKg: defaultWeightKg ?? this.defaultWeightKg,
      defaultReps: defaultReps ?? this.defaultReps,
      defaultSets: defaultSets ?? this.defaultSets,
    );
  }
}
