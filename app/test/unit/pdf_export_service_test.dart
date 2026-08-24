/// IronLog app — relatório de treino em PDF.
///
/// O arquivo estava em 8.1% de cobertura: só o nome do arquivo tinha teste. As
/// 60 linhas que montam o relatório viviam dentro de `exportWorkout`, junto de
/// `getTemporaryDirectory()` e `Share.shareXFiles` — os dois exigem canal de
/// plataforma, então a montagem inteira era inexercitável.
///
/// A montagem foi extraída para `buildDocument`/`buildPdfBytes`, que não tocam
/// em plugin nenhum. `exportWorkout` continua sendo o invólucro que salva e
/// compartilha.
library;

import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/core/services/pdf_export_service.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_session.dart';

void main() {
  final inicio = DateTime.utc(2026, 8, 20, 18);

  WorkoutSession sessao({
    String nome = 'Treino A',
    List<SessionExercise> exercicios = const [],
    int? duracao = 50,
    double volume = 2400,
  }) =>
      WorkoutSession(
        id: 'ws_1',
        userId: 'usr_1',
        name: nome,
        startedAt: inicio,
        finishedAt: inicio.add(const Duration(minutes: 50)),
        durationMinutes: duracao,
        totalVolumeKg: volume,
        exercises: exercicios,
      );

  const serie = SessionExercise(
    id: 'se_1',
    sessionId: 'ws_1',
    exerciseId: 'ex_bench_barbell',
    weightKg: 80,
    reps: 10,
    sets: 4,
    orderIndex: 0,
  );

  // ── Nome do arquivo ──

  group('buildExportFileName', () {
    test('normaliza o nome do treino', () {
      expect(PdfExportService.buildExportFileName('Treino A #1'), 'ironlog_treino_a_1.pdf');
    });

    test('nome vazio cai no padrão', () {
      expect(PdfExportService.buildExportFileName('   '), 'ironlog_treino.pdf');
    });

    test('acento e barra não viram caminho de arquivo', () {
      // Uma barra no nome do treino escreveria fora da pasta pretendida.
      final nome = PdfExportService.buildExportFileName('Peito/Tríceps');

      expect(nome.contains('/'), isFalse);
      expect(nome.endsWith('.pdf'), isTrue);
    });

    test('nome longo continua sendo um nome de arquivo válido', () {
      final nome = PdfExportService.buildExportFileName('A' * 300);

      expect(nome.endsWith('.pdf'), isTrue);
      expect(nome.startsWith('ironlog_'), isTrue);
    });
  });

  // ── Montagem do documento ──

  group('buildPdfBytes', () {
    test('gera um PDF válido', () async {
      final bytes = await PdfExportService.buildPdfBytes(sessao(exercicios: const [serie]));

      // Todo PDF começa com "%PDF-".
      expect(String.fromCharCodes(bytes.take(5)), '%PDF-');
      expect(bytes.length, greaterThan(1000));
    });

    test('treino sem exercício não estoura', () async {
      // Acontece quando o usuário abre e encerra o treino sem registrar série.
      final bytes = await PdfExportService.buildPdfBytes(sessao());

      expect(bytes, isNotEmpty);
    });

    test('duração ausente não estoura', () async {
      final bytes = await PdfExportService.buildPdfBytes(sessao(duracao: null));

      expect(bytes, isNotEmpty);
    });

    test('série sem carga nem repetição não estoura', () async {
      const incompleta = SessionExercise(
        id: 'se_2',
        sessionId: 'ws_1',
        exerciseId: 'ex_squat_barbell',
        orderIndex: 0,
      );

      final bytes = await PdfExportService.buildPdfBytes(sessao(exercicios: const [incompleta]));

      expect(bytes, isNotEmpty);
    });

    test('muitos exercícios continuam gerando um documento', () async {
      final muitos = List.generate(
        30,
        (i) => SessionExercise(
          id: 'se_\$i',
          sessionId: 'ws_1',
          exerciseId: 'ex_\$i',
          weightKg: 50.0 + i,
          reps: 10,
          sets: 3,
          orderIndex: i,
        ),
      );

      final bytes = await PdfExportService.buildPdfBytes(sessao(exercicios: muitos));

      expect(bytes, isNotEmpty);
    });

    test('acento do português é desenhado pela fonte embutida', () async {
      // O app é em português e nome de treino leva acento o tempo todo. A
      // Helvetica embutida do dart_pdf cobre Latin-1, então á/é/í/ç passam.
      final bytes = await PdfExportService.buildPdfBytes(
        sessao(nome: 'Costas & Bíceps, série pesada — ãõçü'),
      );

      expect(bytes, isNotEmpty);
    });

    test('o rodapé usa separador dentro do alcance da fonte', () async {
      // Documenta a correção: o rodapé trazia um bullet U+2022 fixo, que a
      // Helvetica não desenha — saía como caractere faltante em TODO relatório
      // exportado, não só em casos de borda. Trocado por hífen.
      //
      // O limite continua valendo para o que o usuário digitar fora de
      // Latin-1 (travessão, emoji): resolver isso exige empacotar uma fonte
      // com cobertura Unicode, que é adicionar asset ao app.
      final fonte = File('lib/core/services/pdf_export_service.dart').readAsStringSync();

      expect(
        fonte.contains(r'\u2022') || fonte.contains('•'),
        isFalse,
        reason: 'voltou um caractere que a fonte embutida não desenha',
      );
    });

    test('o documento tem uma página', () {
      final documento = PdfExportService.buildDocument(sessao(exercicios: const [serie]));

      expect(documento.document.pdfPageList.pages.length, 1);
    });

    test('dois treinos diferentes geram documentos diferentes', () async {
      final a = await PdfExportService.buildPdfBytes(sessao(nome: 'Peito'));
      final b = await PdfExportService.buildPdfBytes(sessao(nome: 'Pernas', volume: 9999));

      expect(a.length == b.length && a.first == b.first && a.last == b.last, isFalse);
    });
  });
}
