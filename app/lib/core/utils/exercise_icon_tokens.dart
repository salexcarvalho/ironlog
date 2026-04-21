import '../branding/iron_branding.dart';

const String _materialSymbolPrefix = 'ms:';

String exerciseIconTokenForModality(String modality) {
  return '$_materialSymbolPrefix${exerciseSymbolForModality(modality)}';
}

String exerciseSymbolForModality(String modality) {
  return IronBrandIcons.symbolForModality(modality);
}

String exerciseIconTokenForExercise({
  required String exerciseId,
  required String modality,
}) {
  return '$_materialSymbolPrefix'
      '${exerciseSymbolForExercise(exerciseId: exerciseId, modality: modality)}';
}

String exerciseSymbolForExercise({
  required String exerciseId,
  required String modality,
}) {
  final id = exerciseId.toLowerCase();

  // Cardio family
  if (id.contains('running')) return 'directions_run';
  if (id.contains('cycling')) return 'directions_bike';
  if (id.contains('rowing_machine')) return 'rowing';
  if (id.contains('jump_rope')) return 'monitor_heart';

  // HIIT family
  if (id.contains('hiit') || id.contains('interval')) return 'sprint';

  // Mobility / Recovery family
  if (_containsAny(
    id,
    const ['stretch', 'mobility', 'cat_cow', 'thoracic', 'bird_dog'],
  )) {
    return 'self_improvement';
  }

  if (id.contains('plank')) return 'horizontal_rule';
  if (_containsAny(
    id,
    const ['crunch', 'russian_twist', 'leg_raise', 'dead_bug', 'pallof'],
  )) {
    return 'exercise';
  }

  // Strength / Functional family
  if (_containsAny(
    id,
    const [
      'squat',
      'lunge',
      'leg_press',
      'leg_curl',
      'leg_extension',
      'calf_raise',
      'stiff',
      'rdl',
    ],
  )) {
    return 'sports_gymnastics';
  }

  if (_containsAny(
    id,
    const ['row', 'pulldown', 'chin_up', 'face_pull'],
  )) {
    return 'rowing';
  }

  if (id.contains('curl')) return 'fitness_center';

  if (_containsAny(
    id,
    const [
      'bench',
      'press',
      'push_up',
      'pushdown',
      'extension',
      'dips',
      'kickback',
      'fly',
      'pullover',
      'landmine',
      'ohp',
    ],
  )) {
    return 'fitness_center';
  }

  return exerciseSymbolForModality(modality);
}

bool _containsAny(String value, List<String> needles) {
  for (final needle in needles) {
    if (value.contains(needle)) return true;
  }
  return false;
}

bool isMaterialSymbolToken(String? value) {
  if (value == null || value.isEmpty) return false;
  return value.startsWith(_materialSymbolPrefix);
}

String? materialSymbolNameFromToken(String? value) {
  if (!isMaterialSymbolToken(value)) return null;
  final name = value!.substring(_materialSymbolPrefix.length).trim();
  return name.isEmpty ? null : name;
}
