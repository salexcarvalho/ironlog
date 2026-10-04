import '../../../gamification/domain/entities/gamification.dart';
import '../../../workouts/domain/entities/workout_session.dart';

class AiSuggestion {

  const AiSuggestion({
    required this.code,
    required this.title,
    required this.description,
    required this.priority,
  });
  final String code;
  final String title;
  final String description;
  final int priority;
}

class AiProgressionService {
  const AiProgressionService();

  List<AiSuggestion> generate({
    required List<WorkoutSession> sessions,
    required int weeklyGoal,
    required Streak streak,
    required UserLevel level,
    DateTime? now,
  }) {
    final reference = now ?? DateTime.now();
    if (sessions.isEmpty) {
      return const [
        AiSuggestion(
          code: 'start_plan',
          title: 'Comece com consistência',
          description:
              'Monte uma rotina simples de 3 treinos por semana para criar o hábito.',
          priority: 100,
        ),
        AiSuggestion(
          code: 'first_progressive_overload',
          title: 'Defina progressão de carga',
          description:
              'Quando completar todas as séries com técnica boa, aumente 2-5% de carga no próximo treino.',
          priority: 90,
        ),
      ];
    }

    final suggestions = <AiSuggestion>[];
    final sessionsLast7 = sessions
        .where((s) => reference.difference(s.startedAt).inDays <= 7)
        .length;
    final sessionsLast14 = sessions
        .where((s) => reference.difference(s.startedAt).inDays <= 14)
        .toList();

    final firstWeekVolume = sessionsLast14
        .where((s) => reference.difference(s.startedAt).inDays > 7)
        .fold<double>(0, (sum, s) => sum + s.totalVolumeKg);
    final secondWeekVolume = sessionsLast14
        .where((s) => reference.difference(s.startedAt).inDays <= 7)
        .fold<double>(0, (sum, s) => sum + s.totalVolumeKg);

    final uniqueExercises = sessions
        .where((s) => reference.difference(s.startedAt).inDays <= 30)
        .expand((s) => s.exercises.map((e) => e.exerciseId))
        .toSet()
        .length;

    final plateauInsight = _detectPlateauInsight(
      sessions: sessions,
      reference: reference,
    );

    if (sessionsLast7 < weeklyGoal) {
      suggestions.add(
        AiSuggestion(
          code: 'frequency_gap',
          title: 'Ajuste sua frequência semanal',
          description:
              'Você fez $sessionsLast7/$weeklyGoal treinos na última semana. Priorize blocos curtos para bater a meta.',
          priority: 100,
        ),
      );
    } else {
      suggestions.add(
        AiSuggestion(
          code: 'consistency_positive',
          title: 'Consistência em dia',
          description:
              'Ótimo ritmo: $sessionsLast7 treinos nos últimos 7 dias. Mantenha esse padrão por mais 3 semanas.',
          priority: 75,
        ),
      );
    }

    if (firstWeekVolume > 0 && secondWeekVolume < (firstWeekVolume * 0.85)) {
      suggestions.add(
        const AiSuggestion(
          code: 'volume_drop',
          title: 'Volume caiu na semana',
          description:
              'Seu volume total reduziu mais de 15%. Revise carga, descanso e alimentação para recuperar progressão.',
          priority: 95,
        ),
      );
    } else if (secondWeekVolume > firstWeekVolume && secondWeekVolume > 0) {
      suggestions.add(
        const AiSuggestion(
          code: 'volume_up',
          title: 'Volume evoluindo',
          description:
              'Seu volume semanal aumentou. Continue com progressão gradual e técnica controlada.',
          priority: 80,
        ),
      );
    }

    if (plateauInsight != null) {
      suggestions.add(plateauInsight);
    }

    if (uniqueExercises < 6 && sessions.length >= 8) {
      suggestions.add(
        const AiSuggestion(
          code: 'exercise_variety',
          title: 'Adicione variação estratégica',
          description:
              'Inclua 1-2 exercícios acessórios para reduzir platôs e melhorar equilíbrio muscular.',
          priority: 70,
        ),
      );
    }

    if (streak.currentStreak >= 7) {
      suggestions.add(
        AiSuggestion(
          code: 'streak_push',
          title: 'Sequência forte: ${streak.currentStreak} dias',
          description:
              'Aproveite o embalo para consolidar técnica e registrar PRs com segurança.',
          priority: 85,
        ),
      );
    } else {
      suggestions.add(
        const AiSuggestion(
          code: 'streak_recover',
          title: 'Reconstrua sua sequência',
          description:
              'Planeje o próximo treino em até 48h para manter regularidade e evitar quebra de hábito.',
          priority: 78,
        ),
      );
    }

    final xpToNext = level.xpToNextLevel - level.xp;
    suggestions.add(
      AiSuggestion(
        code: 'level_progress',
        title: 'Rumo ao próximo nível',
        description: xpToNext <= 0
            ? 'Você já está pronto para subir de nível. Complete mais um treino.'
            : 'Faltam ~$xpToNext XP para o próximo nível. Mantenha frequência e volume.',
        priority: 60,
      ),
    );

    suggestions.sort((a, b) => b.priority.compareTo(a.priority));
    return suggestions.take(4).toList(growable: false);
  }

  AiSuggestion? _detectPlateauInsight({
    required List<WorkoutSession> sessions,
    required DateTime reference,
  }) {
    final recentSessions = sessions
        .where((s) => reference.difference(s.startedAt).inDays <= 45)
        .toList();
    if (recentSessions.length < 4) return null;

    final byExercise = <String, List<_PlateauPoint>>{};
    for (final session in recentSessions) {
      for (final ex in session.exercises) {
        final weight = ex.weightKg ?? 0;
        final reps = ex.reps ?? 0;
        final sets = ex.sets ?? 0;
        if (weight <= 0 || reps <= 0 || sets <= 0) continue;

        byExercise.putIfAbsent(ex.exerciseId, () => []);
        byExercise[ex.exerciseId]!.add(
          _PlateauPoint(
            startedAt: session.startedAt,
            estimated1rm: _estimate1rm(weight, reps),
            volume: weight * reps * sets,
          ),
        );
      }
    }

    final plateauExercises = <String>[];
    for (final entry in byExercise.entries) {
      final points = entry.value
        ..sort((a, b) => a.startedAt.compareTo(b.startedAt));
      if (points.length < 4) continue;

      final splitIndex = points.length - 2;
      final baseline = points.sublist(0, splitIndex);
      final recent = points.sublist(splitIndex);
      if (baseline.isEmpty || recent.isEmpty) continue;

      final baselineBest =
          baseline.map((p) => p.estimated1rm).reduce((a, b) => a > b ? a : b);
      final recentBest =
          recent.map((p) => p.estimated1rm).reduce((a, b) => a > b ? a : b);

      final baselineVolume =
          baseline.fold<double>(0, (sum, p) => sum + p.volume) /
              baseline.length;
      final recentVolume =
          recent.fold<double>(0, (sum, p) => sum + p.volume) / recent.length;

      final improvementPct = ((recentBest - baselineBest) /
              (baselineBest <= 0 ? 1 : baselineBest)) *
          100;

      final comparableVolume = recentVolume >= (baselineVolume * 0.85);
      if (improvementPct < 2.5 && comparableVolume) {
        plateauExercises.add(entry.key);
      }
    }

    if (plateauExercises.isEmpty) return null;

    final preview =
        plateauExercises.take(2).map(_humanizeExerciseId).join(', ');
    final suffix = plateauExercises.length > 2 ? ' e outros' : '';

    return AiSuggestion(
      code: 'plateau_detected',
      title: 'Platô detectado em exercícios',
      description:
          'Detectamos estagnação em ${plateauExercises.length} exercício(s): '
          '$preview$suffix. Faça 1 semana de deload e ajuste a faixa de reps.',
      priority: 92,
    );
  }

  double _estimate1rm(double weightKg, int reps) {
    if (reps <= 0) return weightKg;
    return weightKg * (1 + (reps / 30));
  }

  String _humanizeExerciseId(String id) {
    return id
        .replaceFirst('ex_', '')
        .split('_')
        .where((part) => part.isNotEmpty)
        .map((part) => '${part[0].toUpperCase()}${part.substring(1)}')
        .join(' ');
  }
}

class _PlateauPoint {

  const _PlateauPoint({
    required this.startedAt,
    required this.estimated1rm,
    required this.volume,
  });
  final DateTime startedAt;
  final double estimated1rm;
  final double volume;
}
