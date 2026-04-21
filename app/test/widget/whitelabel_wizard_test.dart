import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/whitelabel/presentation/screens/whitelabel_screen.dart';

void main() {
  group('WhiteLabel wizard', () {
    testWidgets('valida etapas e salva com payload final', (tester) async {
      Map<String, dynamic>? savedPayload;

      await tester.pumpWidget(
        ProviderScope(
          child: MaterialApp(
            home: WhiteLabelScreen(
              skipInitialLoad: true,
              saveConfigOverride: (payload) async {
                savedPayload = payload;
                return 200;
              },
            ),
          ),
        ),
      );

      await tester.tap(find.text('Próximo'));
      await tester.pumpAndSettle();
      expect(find.text('Visual e Links'), findsNothing);

      await tester.enterText(
        find.widgetWithText(TextField, 'Nome da academia'),
        'Academia Titan',
      );
      await tester.enterText(
        find.widgetWithText(TextField, 'Slug'),
        '--academia',
      );
      await tester.enterText(
        find.widgetWithText(TextField, 'Nome do app (marca)'),
        'Titan App',
      );
      await tester.tap(find.text('Próximo'));
      await tester.pumpAndSettle();
      expect(find.text('Visual e Links'), findsNothing);

      await tester.enterText(
        find.widgetWithText(TextField, 'Slug'),
        'academia-titan',
      );
      await tester.tap(find.text('Próximo'));
      await tester.pumpAndSettle();
      expect(find.text('Visual e Links'), findsOneWidget);

      await tester.enterText(
        find.widgetWithText(TextField, 'Cor primária'),
        '#12345',
      );
      await tester.enterText(
        find.widgetWithText(TextField, 'Cor secundária'),
        '#0B1220',
      );
      await tester.tap(find.text('Próximo'));
      await tester.pumpAndSettle();
      expect(find.text('Onboarding e Publicação'), findsNothing);

      await tester.enterText(
        find.widgetWithText(TextField, 'Cor primária'),
        '#FF6B35',
      );
      await tester.tap(find.text('Próximo'));
      await tester.pumpAndSettle();
      expect(find.text('Onboarding e Publicação'), findsOneWidget);

      await tester.tap(find.text('Salvar branding'));
      await tester.pumpAndSettle();
      expect(savedPayload, isNotNull);
      expect(savedPayload!['gym_slug'], 'academia-titan');
      expect(savedPayload!['primary_color_hex'], '#FF6B35');
    });
  });
}
