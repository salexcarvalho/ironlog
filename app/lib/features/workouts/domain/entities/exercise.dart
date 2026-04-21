/// Pure domain entity — an exercise from the library.
class Exercise {
  final String id;
  final String name;
  final String? muscleGroupId;
  final String modality;
  final String trackingType;
  final String? imageAsset;
  final bool isCustom;
  final String? userId;
  final DateTime createdAt;

  const Exercise({
    required this.id,
    required this.name,
    this.muscleGroupId,
    this.modality = 'strength',
    this.trackingType = 'strength',
    this.imageAsset,
    this.isCustom = false,
    this.userId,
    required this.createdAt,
  });
}

/// Muscle group for categorization.
class MuscleGroup {
  final String id;
  final String name;
  final String colorHex;

  const MuscleGroup({
    required this.id,
    required this.name,
    required this.colorHex,
  });
}
