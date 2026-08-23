/// Pure domain entity — a completed workout session.
class WorkoutSession {

  const WorkoutSession({
    required this.id,
    required this.userId,
    this.templateId,
    required this.name,
    required this.startedAt,
    this.finishedAt,
    this.durationMinutes,
    this.totalVolumeKg = 0,
    this.exercises = const [],
    this.notes,
    this.isSynced = false,
  });
  final String id;
  final String userId;
  final String? templateId;
  final String name;
  final DateTime startedAt;
  final DateTime? finishedAt;
  final int? durationMinutes;
  final double totalVolumeKg;
  final List<SessionExercise> exercises;
  final String? notes;
  final bool isSynced;

  /// Calculate total volume from exercises.
  double get calculatedVolume {
    return exercises.fold<double>(0, (sum, ex) {
      final w = ex.weightKg ?? 0;
      final r = ex.reps ?? 0;
      final s = ex.sets ?? 0;
      return sum + (w * r * s);
    });
  }

  WorkoutSession copyWith({
    String? id,
    String? userId,
    String? templateId,
    String? name,
    DateTime? startedAt,
    DateTime? finishedAt,
    int? durationMinutes,
    double? totalVolumeKg,
    List<SessionExercise>? exercises,
    String? notes,
    bool? isSynced,
  }) {
    return WorkoutSession(
      id: id ?? this.id,
      userId: userId ?? this.userId,
      templateId: templateId ?? this.templateId,
      name: name ?? this.name,
      startedAt: startedAt ?? this.startedAt,
      finishedAt: finishedAt ?? this.finishedAt,
      durationMinutes: durationMinutes ?? this.durationMinutes,
      totalVolumeKg: totalVolumeKg ?? this.totalVolumeKg,
      exercises: exercises ?? this.exercises,
      notes: notes ?? this.notes,
      isSynced: isSynced ?? this.isSynced,
    );
  }
}

/// A single exercise within a completed session.
class SessionExercise {

  const SessionExercise({
    required this.id,
    required this.sessionId,
    required this.exerciseId,
    this.weightKg,
    this.reps,
    this.sets,
    required this.orderIndex,
    this.notes,
    this.isCompleted = true,
  });
  final String id;
  final String sessionId;
  final String exerciseId;
  final double? weightKg;
  final int? reps;
  final int? sets;
  final int orderIndex;
  final String? notes;
  final bool isCompleted;

  double get volume => (weightKg ?? 0) * (reps ?? 0) * (sets ?? 0);

  SessionExercise copyWith({
    String? id,
    String? sessionId,
    String? exerciseId,
    double? weightKg,
    int? reps,
    int? sets,
    int? orderIndex,
    String? notes,
    bool? isCompleted,
  }) {
    return SessionExercise(
      id: id ?? this.id,
      sessionId: sessionId ?? this.sessionId,
      exerciseId: exerciseId ?? this.exerciseId,
      weightKg: weightKg ?? this.weightKg,
      reps: reps ?? this.reps,
      sets: sets ?? this.sets,
      orderIndex: orderIndex ?? this.orderIndex,
      notes: notes ?? this.notes,
      isCompleted: isCompleted ?? this.isCompleted,
    );
  }
}
