import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/workouts/data/repositories/exercise_repository_impl.dart';
import 'package:ironlog/features/workouts/data/repositories/workout_session_repository_impl.dart';
import 'package:ironlog/features/workouts/data/repositories/workout_template_repository_impl.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_session.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_template.dart';
import 'package:ironlog/shared/database/app_database.dart' as dbx;

import 'test_database.dart';

void main() {
  late dbx.AppDatabase db;

  setUp(() async {
    db = createTestDatabase();
    await db.seedMuscleGroups();
    await db.seedExercises();
  });

  tearDown(() => db.close());

  group('ExerciseRepositoryImpl', () {
    late ExerciseRepositoryImpl repo;
    setUp(() => repo = ExerciseRepositoryImpl(db));

    test('a biblioteca semeada aparece agrupada por músculo', () async {
      final all = await repo.getAllExercises();
      expect(all, isNotEmpty);

      final groups = await repo.getMuscleGroups();
      expect(groups, isNotEmpty);

      final chest = await repo.getExercisesByMuscleGroup(groups.first.id);
      expect(chest.every((e) => e.muscleGroupId == groups.first.id), isTrue);
    });

    test('a busca ignora acento e caixa', () async {
      final semAcento = await repo.searchExercises('trice');
      final comAcento = await repo.searchExercises('TRÍCE');

      expect(semAcento.map((e) => e.id).toSet(), comAcento.map((e) => e.id).toSet());
      expect(semAcento, isNotEmpty, reason: 'o catálogo tem exercícios de tríceps');
    });

    test('busca vazia devolve a biblioteca inteira', () async {
      final todos = await repo.getAllExercises();
      final busca = await repo.searchExercises('   ');
      expect(busca.length, todos.length);
    });

    test('exercício customizado percorre criar, editar e remover', () async {
      final created = await repo.createCustomExercise(name: 'Meu Exercício');
      final exercise = created.getOrElse(() => throw StateError('esperava Right'));
      expect(exercise.isCustom, isTrue);

      final updated = await repo.updateCustomExercise(id: exercise.id, name: 'Renomeado');
      expect(updated.getOrElse(() => throw StateError('esperava Right')).name, 'Renomeado');

      expect((await repo.deleteCustomExercise(exercise.id)).isRight(), isTrue);
      expect(await repo.getExerciseById(exercise.id), isNull);
    });

    test('exercício da biblioteca padrão não pode ser editado nem removido', () async {
      final padrao = (await repo.getAllExercises()).firstWhere((e) => !e.isCustom);

      expect((await repo.updateCustomExercise(id: padrao.id, name: 'Hack')).isLeft(), isTrue);
      expect((await repo.deleteCustomExercise(padrao.id)).isLeft(), isTrue);
      expect(await repo.getExerciseById(padrao.id), isNotNull);
    });

    test('nome em branco é recusado', () async {
      expect((await repo.createCustomExercise(name: '   ')).isLeft(), isTrue);
    });
  });

  group('WorkoutTemplateRepositoryImpl', () {
    late WorkoutTemplateRepositoryImpl repo;
    setUp(() => repo = WorkoutTemplateRepositoryImpl(db));

    List<TemplateExercise> exercises(int count, {int startOrder = 0}) => List.generate(
          count,
          (i) => TemplateExercise(
            id: 'ignored_$i',
            templateId: 'ignored',
            exerciseId: 'ex_$i',
            orderIndex: startOrder + i * 10,
          ),
        );

    test('ficha sem exercício é recusada', () async {
      final result = await repo.createTemplate(name: 'Vazia', exercises: const []);
      expect(result.isLeft(), isTrue);
    });

    test('a ordem é reindexada na gravação', () async {
      // orderIndex chega com buracos (0, 10, 20) — como fica depois de
      // arrastar e remover itens no formulário.
      final created = await repo.createTemplate(name: 'PPL', exercises: exercises(3));
      final template = created.getOrElse(() => throw StateError('esperava Right'));

      expect(template.exercises.map((e) => e.orderIndex), [0, 1, 2]);
    });

    test('atualizar substitui a lista inteira de exercícios', () async {
      final created = await repo.createTemplate(name: 'PPL', exercises: exercises(3));
      final template = created.getOrElse(() => throw StateError('esperava Right'));

      final updated = await repo.updateTemplate(
        template.copyWith(name: 'PPL v2', exercises: exercises(1)),
      );
      final result = updated.getOrElse(() => throw StateError('esperava Right'));

      expect(result.name, 'PPL v2');
      expect(result.exercises.length, 1, reason: 'os dois removidos não podem sobrar');
    });

    test('remover a ficha leva junto os exercícios dela', () async {
      final created = await repo.createTemplate(name: 'PPL', exercises: exercises(2));
      final template = created.getOrElse(() => throw StateError('esperava Right'));

      expect((await repo.deleteTemplate(template.id)).isRight(), isTrue);
      expect(await repo.getTemplate(template.id), isNull);

      final orfaos = await (db.select(db.workoutTemplateExercises)
            ..where((t) => t.templateId.equals(template.id)))
          .get();
      expect(orfaos, isEmpty);
    });

    test('remover ficha inexistente devolve NotFound', () async {
      expect((await repo.deleteTemplate('tpl_nao_existe')).isLeft(), isTrue);
    });
  });

  group('WorkoutSessionRepositoryImpl', () {
    late WorkoutSessionRepositoryImpl repo;
    setUp(() => repo = WorkoutSessionRepositoryImpl(db));

    List<SessionExercise> series({double weight = 50, int reps = 10, int sets = 3}) => [
          SessionExercise(
            id: 'ignored',
            sessionId: 'ignored',
            exerciseId: 'ex_bench_barbell',
            orderIndex: 0,
            weightKg: weight,
            reps: reps,
            sets: sets,
          ),
        ];

    test('a nota do exercício sobrevive ao ir e voltar do banco', () async {
      // `PDR.md` FR-033 pede nota por exercício, texto livre e opcional. O
      // caminho existia inteiro — entidade, coluna, repositório e a tela de
      // detalhe que já exibia `exercise.notes` —, e nenhuma tela oferecia onde
      // escrever. Com o campo na tela de treino ativo, este teste fixa a outra
      // ponta: o que foi escrito tem de voltar igual na leitura.
      final comNota = [
        const SessionExercise(
          id: 'ignored',
          sessionId: 'ignored',
          exerciseId: 'ex_bench_barbell',
          orderIndex: 0,
          weightKg: 50,
          reps: 10,
          sets: 3,
          notes: 'ombro incomodou na última série',
        ),
      ];

      final created = await repo.createSession(name: 'Peito', exercises: comNota);
      final session = created.getOrElse(() => throw StateError('esperava Right'));

      final lida = await repo.getSession(session.id);
      expect(lida?.exercises.single.notes, 'ombro incomodou na última série');
    });

    test('exercício sem nota fica sem nota, não com string vazia', () async {
      final created = await repo.createSession(name: 'Peito', exercises: series());
      final session = created.getOrElse(() => throw StateError('esperava Right'));

      final lida = await repo.getSession(session.id);
      expect(lida?.exercises.single.notes, isNull);
    });

    test('o volume é calculado na criação', () async {
      final created = await repo.createSession(name: 'Peito', exercises: series());
      final session = created.getOrElse(() => throw StateError('esperava Right'));

      expect(session.totalVolumeKg, 50 * 10 * 3);
    });

    test('corrigir a carga recalcula o volume em vez de somar', () async {
      final created = await repo.createSession(name: 'Peito', exercises: series());
      final session = created.getOrElse(() => throw StateError('esperava Right'));
      final exercise = session.exercises.single;

      final updated = await repo.updateSessionExercise(
        session.id,
        exercise.copyWith(weightKg: 60),
      );
      final result = updated.getOrElse(() => throw StateError('esperava Right'));

      expect(result.totalVolumeKg, 60 * 10 * 3,
          reason: 'recalcular evita que a correção some ao valor antigo');
    });

    test('encerrar duas vezes não reescreve a duração', () async {
      final created = await repo.createSession(name: 'Peito', exercises: series());
      final session = created.getOrElse(() => throw StateError('esperava Right'));

      final first = await repo.finishSession(session.id);
      final finished = first.getOrElse(() => throw StateError('esperava Right'));

      final second = await repo.finishSession(session.id);
      final again = second.getOrElse(() => throw StateError('esperava Right'));

      expect(again.finishedAt, finished.finishedAt);
      expect(again.durationMinutes, finished.durationMinutes);
    });

    test('o histórico filtra por intervalo de data', () async {
      await repo.createSession(name: 'Hoje', exercises: series());

      final futuro = DateTime.now().add(const Duration(days: 1));
      expect(await repo.getHistory(from: futuro), isEmpty);

      final passado = DateTime.now().subtract(const Duration(days: 1));
      expect(await repo.getHistory(from: passado), isNotEmpty);
    });

    test('remover o treino leva junto as séries', () async {
      final created = await repo.createSession(name: 'Peito', exercises: series());
      final session = created.getOrElse(() => throw StateError('esperava Right'));

      expect((await repo.deleteSession(session.id)).isRight(), isTrue);

      final orfas = await (db.select(db.workoutSessionExercises)
            ..where((t) => t.sessionId.equals(session.id)))
          .get();
      expect(orfas, isEmpty);
    });

    test('contadores agregados acompanham as gravações', () async {
      expect(await repo.getTotalSessionCount(), 0);

      await repo.createSession(name: 'A', exercises: series());
      await repo.createSession(name: 'B', exercises: series(weight: 100));

      expect(await repo.getTotalSessionCount(), 2);
      expect(await repo.getTotalVolumeAllTime(), (50 * 10 * 3) + (100 * 10 * 3));
    });
  });
}
