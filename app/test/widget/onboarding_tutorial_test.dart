import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:ironlog/features/onboarding/presentation/screens/onboarding_tutorial.dart';

/// O tutorial lê providers (branding, tenant), então precisa de um
/// [ProviderScope] acima dele — sem isso o build morre com
/// "Bad state: No ProviderScope found" antes de renderizar qualquer texto.
Widget _wrap({required VoidCallback onComplete}) {
  return ProviderScope(
    child: MaterialApp(
      home: OnboardingTutorial(onComplete: onComplete),
    ),
  );
}

void main() {
  group('OnboardingTutorial', () {
    testWidgets('skip button completes tutorial', (tester) async {
      var completed = false;

      await tester.pumpWidget(_wrap(onComplete: () => completed = true));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Pular tutorial'));
      await tester.pumpAndSettle();

      expect(completed, isTrue);
    });

    testWidgets('finishing all steps completes tutorial', (tester) async {
      var completed = false;

      await tester.pumpWidget(_wrap(onComplete: () => completed = true));
      await tester.pumpAndSettle();

      for (var i = 0; i < 6; i++) {
        await tester.tap(find.text('Próximo'));
        await tester.pumpAndSettle();
      }

      await tester.tap(find.text('Começar!'));
      await tester.pumpAndSettle();

      expect(completed, isTrue);
    });
  });
}
