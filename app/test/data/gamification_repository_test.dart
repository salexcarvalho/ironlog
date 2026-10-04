import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/gamification/data/repositories/gamification_repository_impl.dart';
import 'package:ironlog/features/gamification/domain/entities/gamification.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_session.dart';
import 'package:ironlog/shared/database/app_database.dart' as dbx;

import 'test_database.dart';

/// Cobre as regras de SPECS.md §6.2 (UpdateStreak) e §6.4 (CalculateXP).
///
/// São as regras que o usuário sente diretamente — perder uma sequência de 30
/// dias por um bug de fuso ou de borda é o tipo de erro que faz desinstalar o
/// app —, e não tinham nenhum teste.
void main() {
  late dbx.AppDatabase db;
  late GamificationRepositoryImpl repo;

  setUp(() {
    db = createTestDatabase();
    repo = GamificationRepositoryImpl(db);
  });

  tearDown(() => db.close());

  WorkoutSession session({int? durationMinutes, int exerciseCount = 3}) {
    return WorkoutSession(
      id: 'ws_test',
      userId: 'local',
      name: 'Treino',
      startedAt: DateTime(2026, 8, 10, 10),
      durationMinutes: durationMinutes,
      exercises: List.generate(
        exerciseCount,
        (i) => SessionExercise(
          id: 'wse_$i',
          sessionId: 'ws_test',
          exerciseId: 'ex_$i',
          orderIndex: i,
          weightKg: 50,
          reps: 10,
          sets: 3,
        ),
      ),
    );
  }

  group('streak — SPECS §6.2', () {
    test('primeiro treino começa a sequência em 1', () async {
      final result = await repo.updateStreak(DateTime(2026, 8, 10));

      expect(result.isRight(), isTrue);
      final streak = result.getOrElse(() => throw StateError('esperava Right'));
      expect(streak.currentStreak, 1);
      expect(streak.longestStreak, 1);
    });

    test('dia consecutivo incrementa', () async {
      await repo.updateStreak(DateTime(2026, 8, 10));
      final result = await repo.updateStreak(DateTime(2026, 8, 11));

      final streak = result.getOrElse(() => throw StateError('esperava Right'));
      expect(streak.currentStreak, 2);
    });

    test('segundo treino no mesmo dia não conta de novo', () async {
      await repo.updateStreak(DateTime(2026, 8, 10, 7));
      final result = await repo.updateStreak(DateTime(2026, 8, 10, 20));

      final streak = result.getOrElse(() => throw StateError('esperava Right'));
      expect(streak.currentStreak, 1, reason: 'dois treinos no mesmo dia são um dia de sequência');
    });

    test('buraco de um dia reinicia em 1 e preserva o recorde', () async {
      await repo.updateStreak(DateTime(2026, 8, 10));
      await repo.updateStreak(DateTime(2026, 8, 11));
      await repo.updateStreak(DateTime(2026, 8, 12));
      // Pula o dia 13.
      final result = await repo.updateStreak(DateTime(2026, 8, 14));

      final streak = result.getOrElse(() => throw StateError('esperava Right'));
      expect(streak.currentStreak, 1);
      expect(streak.longestStreak, 3, reason: 'o recorde não pode regredir');
    });

    test('a hora do dia não influencia a contagem', () async {
      await repo.updateStreak(DateTime(2026, 8, 10, 23, 59));
      final result = await repo.updateStreak(DateTime(2026, 8, 11, 0, 1));

      final streak = result.getOrElse(() => throw StateError('esperava Right'));
      expect(streak.currentStreak, 2, reason: 'dois minutos depois, mas é o dia seguinte');
    });
  });

  group('XP — SPECS §6.4', () {
    // Base fixa da spec §6.4; os bônus são somados sobre ela.
    const base = 50;

    Streak streakOf(int current) => Streak(
          id: 'streak_local',
          userId: 'local',
          currentStreak: current,
          updatedAt: DateTime(2026, 8, 10),
        );

    test('treino sem duração vale só a base', () {
      expect(GamificationRepositoryImpl.xpForSession(session(), streakOf(1)), base);
    });

    test('bônus de duração segue as três faixas', () {
      expect(GamificationRepositoryImpl.xpForSession(session(durationMinutes: 31), streakOf(1)),
          base + 5);
      expect(GamificationRepositoryImpl.xpForSession(session(durationMinutes: 46), streakOf(1)),
          base + 10);
      expect(GamificationRepositoryImpl.xpForSession(session(durationMinutes: 61), streakOf(1)),
          base + 25);
    });

    test('os limites das faixas são exclusivos', () {
      // 30, 45 e 60 minutos exatos ficam na faixa de baixo — a spec diz "> 30".
      expect(GamificationRepositoryImpl.xpForSession(session(durationMinutes: 30), streakOf(1)),
          base);
      expect(GamificationRepositoryImpl.xpForSession(session(durationMinutes: 45), streakOf(1)),
          base + 5);
      expect(GamificationRepositoryImpl.xpForSession(session(durationMinutes: 60), streakOf(1)),
          base + 10);
    });

    test('marcos de sequência dão bônus só no dia exato', () {
      expect(GamificationRepositoryImpl.xpForSession(session(), streakOf(7)), base + 100);
      expect(GamificationRepositoryImpl.xpForSession(session(), streakOf(30)), base + 500);
      expect(GamificationRepositoryImpl.xpForSession(session(), streakOf(8)), base,
          reason: 'o bônus é do marco, não de estar acima dele');
    });
  });

  group('nível', () {
    test('acumula XP sem subir de nível antes do limiar', () async {
      await repo.addXP(50);
      final level = await repo.getUserLevel();

      expect(level.level, 1);
      expect(level.xp, 50);
    });

    test('sobe de nível e carrega o excedente', () async {
      await repo.addXP(130); // limiar do nível 1 é 100
      final level = await repo.getUserLevel();

      expect(level.level, 2);
      expect(level.xp, 30);
    });

    test('um único ganho pode subir mais de um nível', () async {
      // 100 (nv1) + 100 (nv2) + 100 (nv3) + 100 (nv4) = 400 para chegar ao nv5.
      await repo.addXP(450);
      final level = await repo.getUserLevel();

      expect(level.level, 5);
      expect(level.xp, 50);
    });

    test('XP negativo é recusado', () async {
      final result = await repo.addXP(-10);
      expect(result.isLeft(), isTrue);
    });
  });

  group('conquistas', () {
    setUp(() => db.seedAchievements());

    test('o primeiro treino desbloqueia first_step', () async {
      await repo.updateStreak(DateTime(2026, 8, 10));
      // Sem sessões gravadas o contador é zero, então grava uma direto.
      await db.into(db.workoutSessions).insert(
            dbx.WorkoutSessionsCompanion.insert(
              id: 'ws_1',
              userId: 'local',
              name: 'Treino',
              startedAt: DateTime(2026, 8, 10),
            ),
          );

      final result = await repo.checkAndUnlockAchievements(session());
      final unlocked = result.getOrElse(() => throw StateError('esperava Right'));

      expect(unlocked.map((a) => a.code), contains('first_step'));
    });

    test('não desbloqueia a mesma conquista duas vezes', () async {
      await db.into(db.workoutSessions).insert(
            dbx.WorkoutSessionsCompanion.insert(
              id: 'ws_1',
              userId: 'local',
              name: 'Treino',
              startedAt: DateTime(2026, 8, 10),
            ),
          );

      await repo.checkAndUnlockAchievements(session());
      final second = await repo.checkAndUnlockAchievements(session());
      final unlocked = second.getOrElse(() => throw StateError('esperava Right'));

      expect(unlocked, isEmpty);
      final all = await repo.getUnlockedAchievements();
      expect(all.where((a) => a.code == 'first_step').length, 1);
    });

    // O número é o da descrição que o usuário lê na tela — "Experimente 20
    // exercícios diferentes". A regra concedia com 10, e este teste fixava os
    // 10; os dois foram corrigidos juntos. Ver `test_conquistas_do_app.py` na
    // suíte da API, que compara catálogo e regra.
    test('variety_seeker exige 20 exercícios distintos', () async {
      await db.into(db.workoutSessions).insert(
            dbx.WorkoutSessionsCompanion.insert(
              id: 'ws_1',
              userId: 'local',
              name: 'Treino',
              startedAt: DateTime(2026, 8, 10),
            ),
          );

      final poucos = await repo.checkAndUnlockAchievements(session(exerciseCount: 19));
      expect(
        poucos.getOrElse(() => throw StateError('esperava Right')).map((a) => a.code),
        isNot(contains('variety_seeker')),
      );

      final muitos = await repo.checkAndUnlockAchievements(session(exerciseCount: 20));
      expect(
        muitos.getOrElse(() => throw StateError('esperava Right')).map((a) => a.code),
        contains('variety_seeker'),
      );
    });
  });
}
