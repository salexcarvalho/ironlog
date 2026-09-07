import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/workouts/data/repositories/workout_template_repository_impl.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_template.dart';
import 'package:ironlog/features/workouts/presentation/screens/workout_templates_screen.dart';
import 'package:ironlog/shared/database/app_database.dart' as db_lib;
import 'package:ironlog/shared/di/providers.dart';

import '../data/test_database.dart';

/// Editar ficha e reordenar exercícios (`PDR.md` FR-021 e FR-023).
///
/// FR-021 pede "modify exercises and defaults": o item "Editar" do menu existia
/// e o corpo do `case` era `// TODO: edit template`. `updateTemplate` estava
/// escrito no repositório, testado, e sem nenhum chamador.
///
/// FR-023 pede "drag-and-drop": a lista de exercícios do diálogo era um
/// `ListView` comum com um ícone de alça de arrastar que não arrastava nada — a
/// promessa desenhada na tela, sem o comportamento atrás.
void main() {
  late db_lib.AppDatabase db;

  setUp(() => db = createTestDatabase());
  tearDown(() => db.close());

  Future<WorkoutTemplate> semearModelo() async {
    // O diálogo resolve `exerciseId` -> nome para montar a lista, então o
    // catálogo precisa existir. Em runtime ele vem semeado; aqui não.
    for (final exercicio in const [
      ('ex_bench_barbell', 'Supino Reto'),
      ('ex_pushup', 'Flexão'),
    ]) {
      await db.into(db.exercises).insert(
            db_lib.ExercisesCompanion.insert(
              id: exercicio.$1,
              name: exercicio.$2,
            ),
          );
    }

    final repo = WorkoutTemplateRepositoryImpl(db);
    final criado = await repo.createTemplate(
      name: 'Peito & Tríceps',
      exercises: const [
        TemplateExercise(
          id: 'ignored',
          templateId: 'ignored',
          exerciseId: 'ex_bench_barbell',
          orderIndex: 0,
        ),
        TemplateExercise(
          id: 'ignored',
          templateId: 'ignored',
          exerciseId: 'ex_pushup',
          orderIndex: 1,
        ),
      ],
    );
    return criado.getOrElse(() => throw StateError('esperava Right'));
  }

  Future<void> abrirTela(WidgetTester tester) async {
    await tester.binding.setSurfaceSize(const Size(500, 1200));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      ProviderScope(
        overrides: [databaseProvider.overrideWithValue(db)],
        child: const MaterialApp(home: WorkoutTemplatesScreen()),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets('o menu Editar abre a ficha com nome e exercícios preenchidos',
      (tester) async {
    await semearModelo();
    await abrirTela(tester);

    expect(find.text('Peito & Tríceps'), findsOneWidget);

    await tester.tap(find.byIcon(Icons.more_vert).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Editar'));
    await tester.pumpAndSettle();

    expect(find.text('Editar Treino'), findsOneWidget,
        reason: 'FR-021: o menu Editar não podia continuar sendo um TODO');
    expect(find.widgetWithText(TextField, 'Peito & Tríceps'), findsOneWidget);
    expect(find.text('Exercícios: 2'), findsOneWidget);
  });

  testWidgets('a lista de exercícios da ficha é arrastável', (tester) async {
    await semearModelo();
    await abrirTela(tester);

    await tester.tap(find.byIcon(Icons.more_vert).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Editar'));
    await tester.pumpAndSettle();

    expect(find.byType(ReorderableListView), findsOneWidget,
        reason: 'FR-023 pede arrastar e soltar, não um ícone de alça decorativo');
    expect(find.byType(ReorderableDragStartListener), findsNWidgets(2));
  });

  testWidgets('salvar a edição grava o nome novo', (tester) async {
    final modelo = await semearModelo();
    await abrirTela(tester);

    await tester.tap(find.byIcon(Icons.more_vert).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Editar'));
    await tester.pumpAndSettle();

    await tester.enterText(
        find.widgetWithText(TextField, 'Peito & Tríceps'), 'Peito pesado');
    await tester.pump();

    await tester.tap(find.widgetWithText(ElevatedButton, 'Salvar'));
    await tester.pumpAndSettle();

    final salvo = await WorkoutTemplateRepositoryImpl(db).getTemplate(modelo.id);
    expect(salvo?.name, 'Peito pesado');
    expect(salvo?.exercises.length, 2,
        reason: 'editar o nome não pode perder os exercícios');
  });
}
