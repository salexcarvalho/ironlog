/// IronLog app — texto de compartilhamento.
///
/// O arquivo estava em 35% e tinha um teste só. `shareEvolution` e
/// `shareStreak` montavam o texto **inline**, colado no `Share.share`, que
/// exige canal de plataforma — então a montagem era inexercitável.
///
/// Este é o texto que o usuário publica em rede social. Um erro aqui não
/// derruba nada: sai errado no post de outra pessoa.
library;

import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/core/branding/iron_branding.dart';
import 'package:ironlog/core/services/workout_share_service.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_session.dart';

void main() {
  final inicio = DateTime(2026, 8, 20, 18);

  WorkoutSession sessao({
    String nome = 'Peito e Tríceps',
    List<SessionExercise> exercicios = const [],
    int? duracao = 50,
    double volume = 2400,
  }) =>
      WorkoutSession(
        id: 'ws_1',
        userId: 'usr_1',
        name: nome,
        startedAt: inicio,
        durationMinutes: duracao,
        totalVolumeKg: volume,
        exercises: exercicios,
      );

  SessionExercise serie({double? carga = 80, int? reps = 10, int? sets = 4, String id = 'se_1'}) =>
      SessionExercise(
        id: id,
        sessionId: 'ws_1',
        exerciseId: 'ex_bench_barbell',
        weightKg: carga,
        reps: reps,
        sets: sets,
        orderIndex: 0,
      );

  // ── Resumo de treino ──

  group('formatWorkoutForShare', () {
    test('traz nome, data, duração e contagem', () {
      final texto = WorkoutShareService.formatWorkoutForShare(sessao(exercicios: [serie()]));

      expect(texto, contains('Peito e Tríceps'));
      expect(texto, contains('20/08/2026'));
      expect(texto, contains('50 min'));
      expect(texto, contains('1 exercícios'));
    });

    test('o volume sai em toneladas com uma casa', () {
      final texto = WorkoutShareService.formatWorkoutForShare(sessao(volume: 3750));

      expect(texto, contains('3.8t'), reason: 'arredonda para uma casa');
    });

    test('lista cada série com carga', () {
      final texto = WorkoutShareService.formatWorkoutForShare(
        sessao(exercicios: [serie(), serie(carga: 30, reps: 12, sets: 3, id: 'se_2')]),
      );

      expect(texto, contains('4×10 @ 80.0kg'));
      expect(texto, contains('3×12 @ 30.0kg'));
    });

    test('treino de peso corporal não publica cabeçalho órfão', () {
      // Era o defeito: sem série com carga, o texto trazia "Exercícios:"
      // seguido de nada, logo abaixo de "N exercícios" — parecia erro no post.
      final texto = WorkoutShareService.formatWorkoutForShare(
        sessao(exercicios: [serie(carga: null), serie(carga: 0, id: 'se_2')]),
      );

      expect(texto, isNot(contains('Exercícios:')));
      expect(texto, contains('2 exercícios'), reason: 'a contagem do resumo continua valendo');
    });

    test('treino sem exercício nenhum não publica cabeçalho órfão', () {
      final texto = WorkoutShareService.formatWorkoutForShare(sessao());

      expect(texto, isNot(contains('Exercícios:')));
      expect(texto, contains('0 exercícios'));
    });

    test('série sem repetição ou sem série sai com zero, não com null', () {
      final texto = WorkoutShareService.formatWorkoutForShare(
        sessao(exercicios: [serie(reps: null, sets: null)]),
      );

      expect(texto, contains('0×0 @ 80.0kg'));
      expect(texto, isNot(contains('null')));
    });

    test('duração ausente vira zero, não null', () {
      final texto = WorkoutShareService.formatWorkoutForShare(sessao(duracao: null));

      expect(texto, contains('0 min'));
      expect(texto, isNot(contains('null')));
    });

    test('traz a marca e a hashtag', () {
      final texto = WorkoutShareService.formatWorkoutForShare(sessao());

      expect(texto, contains(IronBranding.appName));
      expect(texto, contains(IronBranding.socialHashtag));
    });
  });

  // ── Evolução ──

  group('formatEvolutionForShare', () {
    String evolucao({double inicial = 60, double atual = 80, double pct = 33.3}) =>
        WorkoutShareService.formatEvolutionForShare(
          exerciseName: 'Supino Reto',
          startWeight: inicial,
          currentWeight: atual,
          progressPct: pct,
        );

    test('traz o exercício e as duas cargas', () {
      final texto = evolucao();

      expect(texto, contains('Supino Reto'));
      expect(texto, contains('Inicial: 60.0kg'));
      expect(texto, contains('Atual: 80.0kg'));
    });

    test('progresso positivo leva o sinal de mais', () {
      // Sem o sinal, "33.3%" não diz se subiu ou caiu.
      expect(evolucao(pct: 41.5), contains('+41.5%'));
    });

    test('progresso negativo mantém o sinal de menos, sem duplicar', () {
      final texto = evolucao(inicial: 80, atual: 60, pct: -25);

      expect(texto, contains('-25.0%'));
      expect(texto, isNot(contains('+-')));
    });

    test('progresso zero leva o sinal de mais', () {
      // `>= 0` inclui o zero: "+0.0%" lê melhor que "0.0%" solto.
      expect(evolucao(pct: 0), contains('+0.0%'));
    });

    test('traz a marca e as hashtags', () {
      final texto = evolucao();

      expect(texto, contains(IronBranding.appName));
      expect(texto, contains('#Evolução'));
    });
  });

  // ── Sequência ──

  group('formatStreakForShare', () {
    test('traz a sequência atual e o recorde', () {
      final texto = WorkoutShareService.formatStreakForShare(currentStreak: 12, longestStreak: 30);

      expect(texto, contains('atual: 12 dias'));
      expect(texto, contains('Recorde: 30 dias'));
    });

    test('sequência zerada não estoura', () {
      final texto = WorkoutShareService.formatStreakForShare(currentStreak: 0, longestStreak: 0);

      expect(texto, contains('0 dias'));
    });

    test('sequência em curso maior que o recorde antigo é publicada como está', () {
      // Quem decide o recorde é o servidor; o texto só reporta.
      final texto = WorkoutShareService.formatStreakForShare(currentStreak: 50, longestStreak: 10);

      expect(texto, contains('atual: 50 dias'));
      expect(texto, contains('Recorde: 10 dias'));
    });

    test('traz a marca e a hashtag', () {
      final texto = WorkoutShareService.formatStreakForShare(currentStreak: 5, longestStreak: 5);

      expect(texto, contains(IronBranding.appName));
      expect(texto, contains('#Streak'));
    });
  });

  // ── Contrato comum ──

  test('nenhum dos três textos vaza a palavra null', () {
    // É o modo de falha típico de texto montado com interpolação: um campo
    // opcional ausente vira "null" no meio do post.
    final textos = [
      WorkoutShareService.formatWorkoutForShare(
        sessao(duracao: null, exercicios: [serie(carga: null, reps: null, sets: null)]),
      ),
      WorkoutShareService.formatEvolutionForShare(
        exerciseName: 'X',
        startWeight: 0,
        currentWeight: 0,
        progressPct: 0,
      ),
      WorkoutShareService.formatStreakForShare(currentStreak: 0, longestStreak: 0),
    ];

    for (final texto in textos) {
      expect(texto, isNot(contains('null')));
      expect(texto.trim(), isNotEmpty);
    }
  });
}
