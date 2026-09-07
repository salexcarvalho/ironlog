import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_template.dart';
import 'package:ironlog/features/workouts/presentation/screens/active_workout_screen.dart';
import 'package:ironlog/shared/database/app_database.dart' as db_lib;
import 'package:ironlog/shared/di/providers.dart';

import '../data/test_database.dart';

/// Nota por exercício durante o treino (`PDR.md` FR-033: "free text, optional").
///
/// A entidade tinha o campo, o banco tinha a coluna, o repositório gravava e a
/// tela de detalhe já exibia `exercise.notes` — e nenhuma tela do app oferecia
/// onde escrever. O caminho existia inteiro menos a entrada.
void main() {
  late db_lib.AppDatabase db;

  setUp(() => db = createTestDatabase());
  tearDown(() => db.close());

  WorkoutTemplate template() => WorkoutTemplate(
        id: 'tpl_1',
        userId: 'local',
        name: 'Treino A',
        exercises: const [
          TemplateExercise(
            id: 'te_1',
            templateId: 'tpl_1',
            exerciseId: 'ex_supino',
            orderIndex: 0,
            defaultWeightKg: 40,
            defaultReps: 10,
            defaultSets: 3,
          ),
        ],
        createdAt: DateTime(2026, 9, 7),
        updatedAt: DateTime(2026, 9, 7),
      );

  /// `pumpAndSettle` não serve aqui: o cronômetro é um `Timer.periodic` e a
  /// árvore nunca fica ociosa. Alguns quadros manuais fecham a animação.
  Future<void> avancarQuadros(WidgetTester tester) async {
    for (var i = 0; i < 10; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
  }

  Future<void> abrirTreino(WidgetTester tester) async {
    await tester.binding.setSurfaceSize(const Size(430, 1200));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      ProviderScope(
        overrides: [databaseProvider.overrideWithValue(db)],
        child: MaterialApp(home: ActiveWorkoutScreen(template: template())),
      ),
    );
    // A tela tem um `Timer.periodic` para o cronômetro, então `pumpAndSettle`
    // nunca estabiliza. Alguns quadros bastam para o carregamento assíncrono.
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
  }

  testWidgets('o exercício aceita uma nota em texto livre', (tester) async {
    await abrirTreino(tester);

    // O campo mora dentro do cartão expansível do exercício.
    expect(find.text('Nota (opcional)'), findsNothing);
    await tester.tap(find.byType(ExpansionTile).first);
    await avancarQuadros(tester);

    final campo = find.widgetWithText(TextFormField, 'Nota (opcional)');
    expect(campo, findsOneWidget, reason: 'FR-033 pede nota por exercício');

    await tester.enterText(campo, 'ombro incomodou na última série');
    await tester.pump();

    expect(find.text('ombro incomodou na última série'), findsOneWidget);
  });

  testWidgets('a nota é opcional: dá para concluir sem escrever nada',
      (tester) async {
    await abrirTreino(tester);
    await tester.tap(find.byType(ExpansionTile).first);
    await avancarQuadros(tester);

    final concluir = find.text('Concluir');
    await tester.ensureVisible(concluir);
    await avancarQuadros(tester);
    await tester.tap(concluir);
    await avancarQuadros(tester);

    expect(find.text('1 de 1 exercícios'), findsOneWidget);
  });
}
