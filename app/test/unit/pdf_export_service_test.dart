import 'package:flutter_test/flutter_test.dart';

import 'package:ironlog/core/services/pdf_export_service.dart';

void main() {
  group('PdfExportService', () {
    test('buildExportFileName sanitizes workout names', () {
      final fileName = PdfExportService.buildExportFileName('Treino A #1');
      expect(fileName, 'ironlog_treino_a_1.pdf');
    });

    test('buildExportFileName falls back for empty names', () {
      final fileName = PdfExportService.buildExportFileName('   ');
      expect(fileName, 'ironlog_treino.pdf');
    });
  });
}
