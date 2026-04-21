import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/marketplace/presentation/screens/professional_dashboard_screen.dart';

void main() {
  group('Professional dashboard wizard', () {
    testWidgets('bloqueia inválido e salva payload normalizado',
        (tester) async {
      Map<String, dynamic>? savedPayload;

      await tester.pumpWidget(
        ProviderScope(
          child: MaterialApp(
            home: ProfessionalDashboardScreen(
              skipInitialLoad: true,
              saveProfileOverride: (payload) async {
                savedPayload = payload;
                return 200;
              },
            ),
          ),
        ),
      );

      await tester.tap(find.text('Próximo'));
      await tester.pumpAndSettle();
      expect(find.text('Atendimento'), findsNothing);

      await tester.enterText(
        find.widgetWithText(TextField, 'Nome de exibição'),
        'Ana Souza',
      );
      await tester.tap(find.text('Próximo'));
      await tester.pumpAndSettle();
      expect(find.text('Atendimento'), findsOneWidget);

      await tester.enterText(find.widgetWithText(TextField, 'Estado'), 'S');
      await tester.tap(find.text('Próximo'));
      await tester.pumpAndSettle();
      expect(find.text('Publicação'), findsNothing);

      await tester.enterText(find.widgetWithText(TextField, 'Estado'), 'sp');
      await tester.enterText(
        find.widgetWithText(TextField, 'Preço por sessão (R\$)'),
        '99,90',
      );
      await tester.tap(find.text('Próximo'));
      await tester.pumpAndSettle();
      expect(find.text('Publicação'), findsOneWidget);

      await tester.enterText(
        find.widgetWithText(TextField, 'Contato (URL)'),
        'https://wa.me/5511999999999',
      );
      await tester.tap(find.text('Salvar perfil'));
      await tester.pumpAndSettle();

      expect(savedPayload, isNotNull);
      expect(savedPayload!['state'], 'SP');
      expect(savedPayload!['session_price_brl'], 99.9);
    });
  });
}
