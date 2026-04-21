import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../lib/features/onboarding/presentation/screens/onboarding_tutorial.dart';

void main() {
  group('OnboardingTutorial', () {
    testWidgets('skip button completes tutorial', (tester) async {
      var completed = false;

      await tester.pumpWidget(
        MaterialApp(
          home: OnboardingTutorial(
            onComplete: () => completed = true,
          ),
        ),
      );

      await tester.tap(find.text('Pular tutorial'));
      await tester.pumpAndSettle();

      expect(completed, isTrue);
    });

    testWidgets('finishing all steps completes tutorial', (tester) async {
      var completed = false;

      await tester.pumpWidget(
        MaterialApp(
          home: OnboardingTutorial(
            onComplete: () => completed = true,
          ),
        ),
      );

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
