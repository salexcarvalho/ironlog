import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/auth/presentation/screens/login_screen.dart';

void main() {
  group('Login social', () {
    testWidgets('renderiza botões sociais e fallback para Facebook',
        (tester) async {
      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: LoginScreen(),
          ),
        ),
      );

      expect(find.text('Continuar com Google'), findsOneWidget);
      expect(find.text('Facebook'), findsOneWidget);
      expect(find.text('Apple'), findsOneWidget);

      // A viewport padrão do teste é menor que a tela real e os botões
      // sociais ficam abaixo da dobra; sem rolar até eles o tap não acerta
      // nada e o SnackBar nunca aparece.
      await tester.ensureVisible(find.text('Facebook'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Facebook'));
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Login com Facebook ainda não está disponível'),
        findsOneWidget,
      );
    });

    testWidgets('exibe fallback para Apple', (tester) async {
      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: LoginScreen(),
          ),
        ),
      );

      await tester.ensureVisible(find.text('Apple'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Apple'));
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Login com Apple ainda não está disponível'),
        findsOneWidget,
      );
    });
  });
}
