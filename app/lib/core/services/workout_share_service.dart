import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:share_plus/share_plus.dart';

import '../../features/workouts/domain/entities/workout_session.dart';
import '../branding/iron_branding.dart';

/// Share workout summary as text.
class WorkoutShareService {
  /// Format a workout session for sharing.
  static String formatWorkoutForShare(WorkoutSession session) {
    final date = DateFormat('dd/MM/yyyy').format(session.startedAt);
    final duration = session.durationMinutes ?? 0;
    final volume = session.totalVolumeKg;
    const appTag = IronBranding.socialHashtag;

    final buffer = StringBuffer();
    buffer.writeln('💪 ${IronBranding.appName} - Treino Concluído!');
    buffer.writeln('━━━━━━━━━━━━━━━━━━');
    buffer.writeln('📋 ${session.name}');
    buffer.writeln('📅 $date');
    buffer.writeln('⏱️ $duration min');
    buffer.writeln('💪 ${session.exercises.length} exercícios');
    buffer.writeln('📊 ${(volume / 1000).toStringAsFixed(1)}t volume total');
    buffer.writeln('━━━━━━━━━━━━━━━━━━');

    // Só entram as séries com carga: sem isso, um treino de peso corporal ou
    // de cardio publicava o cabeçalho "Exercícios:" seguido de nada — o
    // resumo já contava "N exercícios" logo acima, então a lista vazia
    // parecia erro. Agora o cabeçalho só aparece quando há o que listar.
    final comCarga = session.exercises.where((ex) => (ex.weightKg ?? 0) > 0).toList();
    if (comCarga.isNotEmpty) {
      buffer.writeln('Exercícios:');
      for (final ex in comCarga) {
        buffer.writeln(
            '• ${ex.sets ?? 0}×${ex.reps ?? 0} @ ${ex.weightKg!.toStringAsFixed(1)}kg');
      }
      buffer.writeln('━━━━━━━━━━━━━━━━━━');
    }
    buffer.writeln('$appTag #Treino');

    return buffer.toString();
  }

  /// Share workout via system share sheet.
  static Future<void> shareWorkout(WorkoutSession session) async {
    final text = formatWorkoutForShare(session);
    await Share.share(text,
        subject: '${IronBranding.appName} - ${session.name}');
  }

  /// Monta o texto de evolução sem tocar no share sheet.
  ///
  /// A montagem vivia dentro de `shareEvolution`, colada no
  /// `Share.share` — que exige canal de plataforma. Este é o texto que o
  /// usuário publica; separá-lo é o que permite verificá-lo.
  static String formatEvolutionForShare({
    required String exerciseName,
    required double startWeight,
    required double currentWeight,
    required double progressPct,
  }) {
    final buffer = StringBuffer();
    buffer.writeln('📈 ${IronBranding.appName} - Evolução!');
    buffer.writeln('━━━━━━━━━━━━━━━━━━');
    buffer.writeln('🏋️ $exerciseName');
    buffer.writeln('📊 Inicial: ${startWeight.toStringAsFixed(1)}kg');
    buffer.writeln('📊 Atual: ${currentWeight.toStringAsFixed(1)}kg');
    buffer.writeln(
        '📈 Progresso: ${progressPct >= 0 ? '+' : ''}${progressPct.toStringAsFixed(1)}%');
    buffer.writeln('━━━━━━━━━━━━━━━━━━');
    buffer.writeln('${IronBranding.socialHashtag} #Evolução #Fitness');

    return buffer.toString();
  }

  /// Share evolution progress.
  static Future<void> shareEvolution({
    required String exerciseName,
    required double startWeight,
    required double currentWeight,
    required double progressPct,
  }) async {
    await Share.share(
      formatEvolutionForShare(
        exerciseName: exerciseName,
        startWeight: startWeight,
        currentWeight: currentWeight,
        progressPct: progressPct,
      ),
      subject: '${IronBranding.appName} - Evolução de $exerciseName',
    );
  }

  /// Monta o texto de sequência sem tocar no share sheet.
  static String formatStreakForShare({
    required int currentStreak,
    required int longestStreak,
  }) {
    final buffer = StringBuffer();
    buffer.writeln('🔥 ${IronBranding.appName} - Sequência de Treinos!');
    buffer.writeln('━━━━━━━━━━━━━━━━━━');
    buffer.writeln('🔥 Sequência atual: $currentStreak dias');
    buffer.writeln('🏆 Recorde: $longestStreak dias');
    buffer.writeln('━━━━━━━━━━━━━━━━━━');
    buffer.writeln('${IronBranding.socialHashtag} #Streak #Fitness');

    return buffer.toString();
  }

  /// Share streak achievement.
  static Future<void> shareStreak({
    required int currentStreak,
    required int longestStreak,
  }) async {
    await Share.share(
      formatStreakForShare(currentStreak: currentStreak, longestStreak: longestStreak),
      subject: '${IronBranding.appName} - Sequência de $currentStreak dias',
    );
  }
}

/// Share button widget for workout detail screen.
class ShareWorkoutButton extends StatelessWidget {

  const ShareWorkoutButton({required this.session, super.key});
  final WorkoutSession session;

  @override
  Widget build(BuildContext context) {
    return IconButton(
      icon: const Icon(Icons.share),
      tooltip: 'Compartilhar treino',
      onPressed: () async {
        try {
          await WorkoutShareService.shareWorkout(session);
          if (context.mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(content: Text('Treino compartilhado com sucesso')),
            );
          }
        } catch (e) {
          if (context.mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Erro ao compartilhar: $e')),
            );
          }
        }
      },
    );
  }
}
