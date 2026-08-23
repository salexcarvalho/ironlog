import 'dart:io';

import 'package:dartz/dartz.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';

import '../../features/workouts/domain/entities/workout_session.dart';
import '../branding/iron_branding.dart';
import '../errors/failures.dart';

/// CSV Export Service for workout data.
class CsvExportService {
  /// Export workout sessions to CSV format.
  static String sessionsToCsv(List<WorkoutSession> sessions) {
    final buffer = StringBuffer();

    // Header
    buffer.writeln('Data,Treino,Duração (min),Exercícios,Volume (kg),Notas');

    // Data rows
    for (final session in sessions) {
      buffer.writeln([
        _formatDate(session.startedAt),
        _escapeCsv(session.name),
        session.durationMinutes ?? 0,
        session.exercises.length,
        session.totalVolumeKg.toStringAsFixed(2),
        _escapeCsv(session.notes ?? ''),
      ].join(','));
    }

    return buffer.toString();
  }

  /// Export detailed workout data to CSV (one row per exercise).
  static String detailedSessionsToCsv(List<WorkoutSession> sessions) {
    final buffer = StringBuffer();

    // Header
    buffer
        .writeln('Data,Treino,Exercício,Peso (kg),Reps,Sets,Volume (kg),Notas');

    // Data rows
    for (final session in sessions) {
      for (final exercise in session.exercises) {
        if (exercise.weightKg != null && exercise.weightKg! > 0) {
          buffer.writeln([
            _formatDate(session.startedAt),
            _escapeCsv(session.name),
            _escapeCsv(exercise.exerciseId), // TODO: Resolve exercise name
            exercise.weightKg!.toStringAsFixed(2),
            exercise.reps ?? 0,
            exercise.sets ?? 0,
            (exercise.weightKg! * (exercise.reps ?? 0) * (exercise.sets ?? 0))
                .toStringAsFixed(2),
            _escapeCsv(exercise.notes ?? ''),
          ].join(','));
        }
      }
    }

    return buffer.toString();
  }

  /// Save CSV to file and share.
  static Future<void> exportAndShare(String csvContent, String filename) async {
    final directory = await getTemporaryDirectory();
    final file = File('${directory.path}/$filename');
    await file.writeAsString(csvContent);

    await Share.shareXFiles(
      [XFile(file.path)],
      subject: '${IronBranding.appName} Export',
      text: 'Exportação de treinos do ${IronBranding.appName}',
    );
  }

  /// Check if export is available (free users limited to 1/month).
  static Future<Either<Failure, void>> checkExportLimit({
    required bool isPremium,
    required int exportsThisMonth,
  }) async {
    if (isPremium) return const Right(null);
    if (exportsThisMonth < 1) return const Right(null);

    return const Left(LimitReachedFailure(
        'Limite de exportação atingido. Upgrade para Premium para exportações ilimitadas.'));
  }

  static String _formatDate(DateTime date) {
    return '${date.day.toString().padLeft(2, '0')}/${date.month.toString().padLeft(2, '0')}/${date.year}';
  }

  static String _escapeCsv(String value) {
    if (value.contains(',') || value.contains('"') || value.contains('\n')) {
      return '"${value.replaceAll('"', '""')}"';
    }
    return value;
  }
}
