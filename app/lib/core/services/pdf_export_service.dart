import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import 'package:share_plus/share_plus.dart';

import '../../features/workouts/domain/entities/workout_session.dart';
import '../branding/iron_branding.dart';

/// PDF Export Service for workouts.
class PdfExportService {
  static String buildExportFileName(String workoutName) {
    final sanitized = workoutName
        .trim()
        .toLowerCase()
        .replaceAll(RegExp(r'\s+'), '_')
        .replaceAll(RegExp(r'[^a-z0-9_]+'), '');
    return '${IronBranding.appSlug}_${sanitized.isEmpty ? 'treino' : sanitized}.pdf';
  }

  /// Generate and share a PDF for a workout session.
  /// Monta o documento sem tocar em plugin nenhum.
  ///
  /// A montagem vivia dentro de `exportWorkout`, junto de
  /// `getTemporaryDirectory()` e `Share.shareXFiles` — os dois exigem canal de
  /// plataforma, o que deixava as 60 linhas de layout do relatório
  /// inexercitáveis. Só o nome do arquivo tinha teste.
  static pw.Document buildDocument(WorkoutSession session) {
    final pdf = pw.Document();

    pdf.addPage(
      pw.Page(
        pageFormat: PdfPageFormat.a4,
        build: (context) => pw.Column(
          crossAxisAlignment: pw.CrossAxisAlignment.start,
          children: [
            // Header
            pw.Container(
              padding: const pw.EdgeInsets.all(20),
              decoration: pw.BoxDecoration(
                color: PdfColor.fromHex('#FF6B35'),
                borderRadius: const pw.BorderRadius.all(pw.Radius.circular(8)),
              ),
              child: pw.Column(
                crossAxisAlignment: pw.CrossAxisAlignment.start,
                children: [
                  pw.Text(
                    IronBranding.appName,
                    style: const pw.TextStyle(
                      fontSize: 24,
                      fontWeight: pw.FontWeight.bold,
                      color: PdfColors.white,
                    ),
                  ),
                  pw.SizedBox(height: 8),
                  pw.Text(
                    session.name,
                    style: const pw.TextStyle(
                      fontSize: 18,
                      color: PdfColors.white,
                    ),
                  ),
                ],
              ),
            ),
            pw.SizedBox(height: 20),

            // Stats
            pw.Row(
              children: [
                _buildStatBox('Duração', '${session.durationMinutes ?? 0} min'),
                pw.SizedBox(width: 10),
                _buildStatBox('Exercícios', '${session.exercises.length}'),
                pw.SizedBox(width: 10),
                _buildStatBox('Volume',
                    '${(session.totalVolumeKg / 1000).toStringAsFixed(1)}t'),
              ],
            ),
            pw.SizedBox(height: 20),

            // Exercises
            pw.Text(
              'Exercícios',
              style: const pw.TextStyle(fontSize: 16, fontWeight: pw.FontWeight.bold),
            ),
            pw.SizedBox(height: 10),

            ...session.exercises.map((ex) => _buildExerciseRow(ex)),

            pw.Spacer(),

            // Footer
            pw.Text(
              // Separador ASCII de propósito: a fonte embutida do dart_pdf
              // (Helvetica) não tem o bullet U+2022, e ele saía como caractere
              // faltante em TODO relatório exportado. Acentos passam — o
              // alcance da Helvetica é Latin-1 —, mas o que estiver fora dele
              // não desenha.
              'Gerado por ${IronBranding.appName} - ${DateTime.now().toString().split(' ').first}',
              style: const pw.TextStyle(fontSize: 10, color: PdfColors.grey),
            ),
          ],
        ),
      ),
    );

    return pdf;
  }

  /// Bytes do relatório pronto — o que vai para o arquivo.
  static Future<Uint8List> buildPdfBytes(WorkoutSession session) =>
      buildDocument(session).save();

  static Future<void> exportWorkout(WorkoutSession session) async {
    final pdf = buildDocument(session);

    // Save and share
    final output = await getTemporaryDirectory();
    final file = File('${output.path}/${buildExportFileName(session.name)}');
    await file.writeAsBytes(await pdf.save());

    await Share.shareXFiles([XFile(file.path)],
        text: '${IronBranding.appName} - ${session.name}');
  }

  static pw.Widget _buildStatBox(String label, String value) {
    return pw.Expanded(
      child: pw.Container(
        padding: const pw.EdgeInsets.all(12),
        decoration: pw.BoxDecoration(
          color: PdfColor.fromHex('#1E1E1E'),
          borderRadius: const pw.BorderRadius.all(pw.Radius.circular(8)),
        ),
        child: pw.Column(
          children: [
            pw.Text(
              value,
              style: pw.TextStyle(
                fontSize: 16,
                fontWeight: pw.FontWeight.bold,
                color: PdfColor.fromHex('#FF6B35'),
              ),
            ),
            pw.SizedBox(height: 4),
            pw.Text(
              label,
              style: const pw.TextStyle(fontSize: 10, color: PdfColors.grey),
            ),
          ],
        ),
      ),
    );
  }

  static pw.Widget _buildExerciseRow(SessionExercise exercise) {
    return pw.Container(
      margin: const pw.EdgeInsets.only(bottom: 8),
      padding: const pw.EdgeInsets.all(12),
      decoration: pw.BoxDecoration(
        color: PdfColor.fromHex('#252525'),
        borderRadius: const pw.BorderRadius.all(pw.Radius.circular(8)),
      ),
      child: pw.Row(
        mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
        children: [
          pw.Text(exercise.exerciseId, style: const pw.TextStyle(fontSize: 12)),
          if (exercise.weightKg != null && exercise.weightKg! > 0)
            pw.Text(
              '${exercise.sets ?? 0}×${exercise.reps ?? 0} @ ${exercise.weightKg!.toStringAsFixed(1)}kg',
              style: const pw.TextStyle(fontSize: 12, color: PdfColors.grey),
            ),
        ],
      ),
    );
  }
}

/// Button to export workout as PDF.
class ExportPdfButton extends StatelessWidget {

  const ExportPdfButton({required this.session, super.key});
  final WorkoutSession session;

  @override
  Widget build(BuildContext context) {
    return IconButton(
      icon: const Icon(Icons.picture_as_pdf),
      tooltip: 'Exportar PDF',
      onPressed: () async {
        try {
          await PdfExportService.exportWorkout(session);
          if (context.mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(content: Text('PDF exportado com sucesso')),
            );
          }
        } catch (e) {
          if (context.mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Erro ao exportar: $e')),
            );
          }
        }
      },
    );
  }
}
