/// IronLog app — CloudRestoreService.
///
/// Estava com 0% de cobertura. É o caminho que traz de volta o histórico do
/// usuário depois de reinstalar o app ou trocar de aparelho — a metade que
/// fecha o laço do `CloudSyncService`.
///
/// A auditoria encontrou o outro lado dele quebrado: `/sync/pull` devolvia
/// `workout_templates: []` fixo, embora este serviço leia exatamente essa
/// chave. `restoredTemplates` era sempre 0 e ninguém percebia, porque o
/// restore reportava sucesso.
library;

import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ironlog/core/services/cloud_restore_service.dart';
import 'package:ironlog/core/services/cloud_sync_service.dart';
import 'package:ironlog/shared/database/app_database.dart' as dbx;

import '../data/test_database.dart';

void main() {
  late dbx.AppDatabase db;
  late CloudRestoreService restore;

  const usuario = 'usr_1';

  setUp(() async {
    db = createTestDatabase();
    restore = CloudRestoreService(db);
    CloudSyncService().resetForTesting();
    await CloudSyncService().initialize(
      baseUrl: 'https://api.exemplo/api/v1',
      authToken: 'token-123',
      isPremium: true,
    );
  });

  tearDown(() async {
    await db.close();
    CloudSyncService().resetForTesting();
  });

  /// Faz o `/sync/pull` responder o payload dado.
  void servidorResponde(Map<String, dynamic> corpo, {int status = 200}) {
    CloudSyncService().setClientForTesting(
      MockClient((_) async => http.Response(jsonEncode({'success': true, 'data': corpo}), status)),
    );
  }

  Map<String, dynamic> sessaoRemota({
    String id = 'ws_1',
    String nome = 'Treino A',
    List<Map<String, dynamic>> exercicios = const [],
  }) =>
      {
        'id': id,
        'name': nome,
        'started_at': '2026-08-20T10:00:00.000Z',
        'finished_at': '2026-08-20T10:50:00.000Z',
        'duration_minutes': 50,
        'total_volume_kg': 2400.0,
        'exercises': exercicios,
      };

  Map<String, dynamic> modeloRemoto({
    String id = 'wt_1',
    String nome = 'Peito e tríceps',
    List<Map<String, dynamic>> exercicios = const [],
  }) =>
      {
        'id': id,
        'name': nome,
        'description': 'Do servidor',
        'exercises': exercicios,
        'created_at': '2026-08-01T10:00:00.000Z',
        'updated_at': '2026-08-20T10:00:00.000Z',
      };

  Future<List<dbx.WorkoutSession>> sessoes() => db.select(db.workoutSessions).get();
  Future<List<dbx.WorkoutTemplate>> modelos() => db.select(db.workoutTemplates).get();

  Future<List<dbx.Streak>> sequencias() => db.select(db.streaks).get();
  Future<List<dbx.UserLevel>> niveis() => db.select(db.userLevels).get();

  // ── Progressão ──

  group('progressão', () {
    // A restauração trazia treino e deixava a progressão para trás: o aparelho
    // voltava com histórico completo e sequência e nível zerados. O servidor
    // guardava os dois desde a correção do push, e o `pull` não os devolvia --
    // `SyncPullResponse` tinha os campos e ninguém os preenchia.

    test('grava a sequência vinda do servidor', () async {
      servidorResponde({
        'workout_sessions': <Map<String, dynamic>>[],
        'workout_templates': <Map<String, dynamic>>[],
        'streak': {
          'id': 'st_srv',
          'current_streak': 12,
          'longest_streak': 30,
          'last_workout_date': '2026-08-24',
          'updated_at': '2026-08-24T10:00:00.000Z',
        },
      });

      await restore.restoreFromCloud(userId: usuario);

      final gravadas = await sequencias();
      expect(gravadas, hasLength(1));
      expect(gravadas.single.currentStreak, 12);
      expect(gravadas.single.longestStreak, 30);
      expect(gravadas.single.userId, usuario);
    });

    test('grava o nível vindo do servidor', () async {
      servidorResponde({
        'workout_sessions': <Map<String, dynamic>>[],
        'workout_templates': <Map<String, dynamic>>[],
        'level': {
          'id': 'lv_srv',
          'level': 7,
          'xp': 4200,
          'title': 'Veterano',
          'updated_at': '2026-08-24T10:00:00.000Z',
        },
      });

      await restore.restoreFromCloud(userId: usuario);

      final gravados = await niveis();
      expect(gravados, hasLength(1));
      expect(gravados.single.level, 7);
      expect(gravados.single.xp, 4200);
      expect(gravados.single.title, 'Veterano');
    });

    test('restaurar duas vezes não duplica nem esbarra no UNIQUE(user_id)', () async {
      // As tabelas têm chave primária `id` e `UNIQUE(user_id)`, e o id do
      // servidor não é necessariamente o que está gravado aqui.
      servidorResponde({
        'workout_sessions': <Map<String, dynamic>>[],
        'workout_templates': <Map<String, dynamic>>[],
        'level': {'id': 'lv_a', 'level': 3, 'xp': 900, 'updated_at': '2026-08-01T10:00:00.000Z'},
      });
      await restore.restoreFromCloud(userId: usuario);

      servidorResponde({
        'workout_sessions': <Map<String, dynamic>>[],
        'workout_templates': <Map<String, dynamic>>[],
        'level': {'id': 'lv_b', 'level': 5, 'xp': 2000, 'updated_at': '2026-08-24T10:00:00.000Z'},
      });
      await restore.restoreFromCloud(userId: usuario);

      final gravados = await niveis();
      expect(gravados, hasLength(1));
      expect(gravados.single.xp, 2000);
    });

    test('sem progressão no payload, nada é inventado', () async {
      // Usuário que nunca treinou: o servidor devolve nulo, e sobrescrever com
      // zeros seria pior que não gravar.
      servidorResponde({
        'workout_sessions': <Map<String, dynamic>>[],
        'workout_templates': <Map<String, dynamic>>[],
        'streak': null,
        'level': null,
      });

      await restore.restoreFromCloud(userId: usuario);

      expect(await sequencias(), isEmpty);
      expect(await niveis(), isEmpty);
    });
  });

  // ── Sessões ──

  group('sessões', () {
    test('grava a sessão vinda do servidor', () async {
      servidorResponde({'workout_sessions': [sessaoRemota()], 'workout_templates': []});

      final resultado = await restore.restoreFromCloud(userId: usuario);

      expect(resultado.isRight(), isTrue);
      resultado.fold((f) => fail('$f'), (r) => expect(r.restoredSessions, 1));

      final linhas = await sessoes();
      expect(linhas.single.id, 'ws_1');
      expect(linhas.single.name, 'Treino A');
      expect(linhas.single.userId, usuario);
      expect(linhas.single.isSynced, isTrue, reason: 'veio do servidor; reenviar seria duplicar');
    });

    test('grava os exercícios da sessão', () async {
      servidorResponde({
        'workout_sessions': [
          sessaoRemota(exercicios: [
            {'exercise_id': 'ex_bench_barbell', 'order_index': 0, 'weight_kg': 80.0, 'reps': 10, 'sets': 4},
            {'exercise_id': 'ex_incline_dumbbell', 'order_index': 1, 'weight_kg': 30.0, 'reps': 12, 'sets': 3},
          ]),
        ],
        'workout_templates': [],
      });

      await restore.restoreFromCloud(userId: usuario);

      final exercicios = await db.select(db.workoutSessionExercises).get();
      expect(exercicios.map((e) => e.exerciseId), ['ex_bench_barbell', 'ex_incline_dumbbell']);
      expect(exercicios.first.weightKg, 80.0);
    });

    test('restaurar duas vezes não duplica a sessão', () async {
      servidorResponde({'workout_sessions': [sessaoRemota()], 'workout_templates': []});

      await restore.restoreFromCloud(userId: usuario);
      await restore.restoreFromCloud(userId: usuario);

      expect((await sessoes()).length, 1);
    });

    test('restaurar duas vezes não duplica os exercícios', () async {
      servidorResponde({
        'workout_sessions': [
          sessaoRemota(exercicios: [
            {'exercise_id': 'ex_squat_barbell', 'order_index': 0},
          ]),
        ],
        'workout_templates': [],
      });

      await restore.restoreFromCloud(userId: usuario);
      await restore.restoreFromCloud(userId: usuario);

      expect((await db.select(db.workoutSessionExercises).get()).length, 1);
    });

    test('sessão sem id é ignorada em vez de derrubar o restore', () async {
      servidorResponde({
        'workout_sessions': [
          {'name': 'Sem id'},
          sessaoRemota(),
        ],
        'workout_templates': [],
      });

      final resultado = await restore.restoreFromCloud(userId: usuario);

      expect(resultado.isRight(), isTrue);
      expect((await sessoes()).length, 1);
    });

    test('exercício sem exercise_id é pulado', () async {
      servidorResponde({
        'workout_sessions': [
          sessaoRemota(exercicios: [
            {'order_index': 0},
            {'exercise_id': 'ex_leg_press', 'order_index': 1},
          ]),
        ],
        'workout_templates': [],
      });

      await restore.restoreFromCloud(userId: usuario);

      final exercicios = await db.select(db.workoutSessionExercises).get();
      expect(exercicios.map((e) => e.exerciseId), ['ex_leg_press']);
    });

    test('data ausente não impede a gravação', () async {
      servidorResponde({
        'workout_sessions': [
          {'id': 'ws_semdata', 'name': 'Treino', 'exercises': []},
        ],
        'workout_templates': [],
      });

      final resultado = await restore.restoreFromCloud(userId: usuario);

      expect(resultado.isRight(), isTrue);
      expect((await sessoes()).single.id, 'ws_semdata');
    });
  });

  // ── Modelos ──

  group('modelos', () {
    test('grava o modelo vindo do servidor', () async {
      // Este era o caminho morto: a API devolvia `workout_templates: []` fixo,
      // então este código nunca rodava em produção.
      servidorResponde({'workout_sessions': [], 'workout_templates': [modeloRemoto()]});

      final resultado = await restore.restoreFromCloud(userId: usuario);

      resultado.fold((f) => fail('$f'), (r) => expect(r.restoredTemplates, 1));
      final linhas = await modelos();
      expect(linhas.single.name, 'Peito e tríceps');
      expect(linhas.single.userId, usuario);
    });

    test('grava os exercícios do modelo e conta certo', () async {
      servidorResponde({
        'workout_sessions': [],
        'workout_templates': [
          modeloRemoto(exercicios: [
            {'exercise_id': 'ex_bench_barbell', 'order_index': 0, 'default_reps': 10, 'default_sets': 4},
            {'exercise_id': 'ex_triceps_pushdown', 'order_index': 1, 'default_reps': 12, 'default_sets': 3},
          ]),
        ],
      });

      await restore.restoreFromCloud(userId: usuario);

      final exercicios = await db.select(db.workoutTemplateExercises).get();
      expect(exercicios.map((e) => e.exerciseId), ['ex_bench_barbell', 'ex_triceps_pushdown']);
      expect(exercicios.first.defaultSets, 4);
      expect((await modelos()).single.exerciseCount, 2, reason: 'a lista do app mostra esse número');
    });

    test('reenvio substitui os exercícios em vez de somar', () async {
      servidorResponde({
        'workout_sessions': [],
        'workout_templates': [
          modeloRemoto(exercicios: [
            {'exercise_id': 'ex_bench_barbell', 'order_index': 0},
          ]),
        ],
      });
      await restore.restoreFromCloud(userId: usuario);

      servidorResponde({
        'workout_sessions': [],
        'workout_templates': [
          modeloRemoto(exercicios: [
            {'exercise_id': 'ex_leg_press', 'order_index': 0},
          ]),
        ],
      });
      await restore.restoreFromCloud(userId: usuario);

      final exercicios = await db.select(db.workoutTemplateExercises).get();
      expect(exercicios.map((e) => e.exerciseId), ['ex_leg_press']);
    });

    test('modelo sem id é ignorado', () async {
      servidorResponde({
        'workout_sessions': [],
        'workout_templates': [
          {'name': 'Sem id'},
          modeloRemoto(),
        ],
      });

      await restore.restoreFromCloud(userId: usuario);

      expect((await modelos()).length, 1);
    });
  });

  // ── Payload e falhas ──

  group('payload e falhas', () {
    test('sessões e modelos juntos são gravados na mesma transação', () async {
      servidorResponde({
        'workout_sessions': [sessaoRemota(), sessaoRemota(id: 'ws_2', nome: 'Treino B')],
        'workout_templates': [modeloRemoto(), modeloRemoto(id: 'wt_2', nome: 'Pernas')],
      });

      final resultado = await restore.restoreFromCloud(userId: usuario);

      resultado.fold((f) => fail('$f'), (r) {
        expect(r.restoredSessions, 2);
        expect(r.restoredTemplates, 2);
      });
      expect((await sessoes()).length, 2);
      expect((await modelos()).length, 2);
    });

    test('payload sem as chaves não estoura', () async {
      servidorResponde({});

      final resultado = await restore.restoreFromCloud(userId: usuario);

      resultado.fold((f) => fail('$f'), (r) {
        expect(r.restoredSessions, 0);
        expect(r.restoredTemplates, 0);
      });
    });

    test('chave com tipo errado é tratada como vazia', () async {
      // Defesa contra mudança de contrato do servidor: um campo que vira
      // objeto não pode derrubar o restore do usuário.
      servidorResponde({'workout_sessions': 'nenhuma', 'workout_templates': 42});

      final resultado = await restore.restoreFromCloud(userId: usuario);
      expect(resultado.isRight(), isTrue);
    });

    test('item que não é objeto é pulado', () async {
      servidorResponde({
        'workout_sessions': ['isso é uma string', sessaoRemota()],
        'workout_templates': [],
      });

      final resultado = await restore.restoreFromCloud(userId: usuario);

      expect(resultado.isRight(), isTrue);
      expect((await sessoes()).length, 1);
    });

    test('erro do servidor vira falha, não exceção', () async {
      CloudSyncService().setClientForTesting(MockClient((_) async => http.Response('', 500)));

      final resultado = await restore.restoreFromCloud(userId: usuario);

      expect(resultado.isLeft(), isTrue);
      expect((await sessoes()), isEmpty);
    });

    test('sem premium o restore falha antes de tocar o banco', () async {
      CloudSyncService().resetForTesting();
      await CloudSyncService().initialize(baseUrl: 'x', authToken: 't', isPremium: false);

      final resultado = await restore.restoreFromCloud(userId: usuario);

      expect(resultado.isLeft(), isTrue);
      expect(await sessoes(), isEmpty);
    });

    test('o userId do parâmetro manda, não o que vier no payload', () async {
      // O servidor devolve o que é do dono do token; gravar outro id aqui
      // esconderia o dado do próprio usuário na consulta local.
      servidorResponde({
        'workout_sessions': [
          {...sessaoRemota(), 'user_id': 'outro_usuario'},
        ],
        'workout_templates': [],
      });

      await restore.restoreFromCloud(userId: usuario);

      expect((await sessoes()).single.userId, usuario);
    });
  });

  group('paginação', () {
    /// Responde uma página por chamada, na ordem dada.
    void servidorPagina(List<Map<String, dynamic>> paginas) {
      var proxima = 0;
      CloudSyncService().setClientForTesting(
        MockClient((_) async {
          final corpo = paginas[proxima.clamp(0, paginas.length - 1)];
          proxima++;
          return http.Response(jsonEncode({'success': true, 'data': corpo}), 200);
        }),
      );
    }

    test('segue has_more até o fim e grava todas as páginas', () async {
      servidorPagina([
        {
          'workout_sessions': [sessaoRemota()],
          'workout_templates': [],
          'has_more': true,
          'next_cursor': 'cursor-1',
        },
        {
          'workout_sessions': [sessaoRemota(id: 'ws_2')],
          'workout_templates': [],
          'has_more': false,
        },
      ]);

      final resultado = await restore.restoreFromCloud(userId: usuario);

      expect(resultado.isRight(), isTrue);
      final ids = (await sessoes()).map((s) => s.id).toSet();
      expect(ids, {'ws_1', 'ws_2'}, reason: 'parar na primeira página perderia metade do histórico');
    });

    test('has_more sem cursor não vira laço infinito', () async {
      servidorPagina([
        {
          'workout_sessions': [sessaoRemota()],
          'workout_templates': [],
          'has_more': true,
        },
      ]);

      final resultado = await restore.restoreFromCloud(userId: usuario);

      expect(resultado.isRight(), isTrue);
      expect((await sessoes()), hasLength(1));
    });
  });

  group('conquistas', () {
    /// Uma página com `quantos` treinos concluídos, todos com volume.
    Map<String, dynamic> historico(int quantos) => {
          'workout_sessions': [
            for (var i = 0; i < quantos; i++)
              {
                ...sessaoRemota(id: 'ws_h$i'),
                'total_volume_kg': 900.0,
                'duration_minutes': 50,
              },
          ],
          'workout_templates': [],
          'has_more': false,
        };

    Future<Set<String>> conquistas() async =>
        (await db.select(db.userAchievements).get()).map((r) => r.achievementId).toSet();

    test('restaurar histórico reacende as conquistas que ele já satisfaz', () async {
      await db.seedAchievements();
      servidorResponde(historico(3));

      await restore.restoreFromCloud(userId: usuario);

      final desbloqueadas = await conquistas();
      expect(
        desbloqueadas,
        contains('ach_first_step'),
        reason: 'as conquistas não trafegam no sync; sem recalcular, quem troca de celular as perde',
      );
      expect(desbloqueadas, contains('ach_half_ton'), reason: '2700 kg restaurados passam de meia tonelada');
    });

    test('sem treino restaurado, nada é desbloqueado', () async {
      await db.seedAchievements();
      servidorResponde({'workout_sessions': [], 'workout_templates': []});

      await restore.restoreFromCloud(userId: usuario);

      expect(await conquistas(), isEmpty);
    });
  });
}
