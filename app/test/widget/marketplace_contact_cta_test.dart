import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/marketplace/presentation/screens/marketplace_screen.dart';

void main() {
  group('Marketplace contact CTA', () {
    testWidgets('mostra botão Abrir WhatsApp para contato wa.me',
        (tester) async {
      await tester.binding.setSurfaceSize(const Size(430, 1000));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: MarketplaceScreen(
              skipInitialLoad: true,
              initialProfessionals: [
                {
                  'display_name': 'Ana Coach',
                  'headline': 'Treino híbrido',
                  'contact_url': 'https://wa.me/5511999999999',
                  'specialties': ['cardio'],
                  'service_modes': ['online'],
                },
              ],
            ),
          ),
        ),
      );

      await tester.tap(find.text('Ana Coach'));
      await tester.pumpAndSettle();

      expect(find.text('Abrir WhatsApp'), findsOneWidget);
    });

    testWidgets('mostra botão Abrir site para URL web padrão', (tester) async {
      await tester.binding.setSurfaceSize(const Size(430, 1000));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: MarketplaceScreen(
              skipInitialLoad: true,
              initialProfessionals: [
                {
                  'display_name': 'Bruno Trainer',
                  'headline': 'Consultoria presencial',
                  'contact_url': 'https://meusite.com',
                  'specialties': ['forca'],
                  'service_modes': ['in_person'],
                },
              ],
            ),
          ),
        ),
      );

      await tester.tap(find.text('Bruno Trainer'));
      await tester.pumpAndSettle();

      expect(find.text('Abrir site'), findsOneWidget);
    });
  });
}
