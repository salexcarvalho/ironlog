/// IronLog app — CloudBackupService.
///
/// `CloudSyncService.push` existia, tinha teste e nenhum chamador: o app só
/// usava `initialize` e `pull`. Este serviço é o que liga o envio ao banco
/// local, e os testes abaixo cobrem as duas decisões que ele toma — o que
/// enviar e o que fazer com a resposta.
library;

import 'dart:convert';

import 'package:drift/drift.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ironlog/core/services/cloud_backup_service.dart';
import 'package:ironlog/core/services/cloud_sync_service.dart';
import 'package:ironlog/shared/database/app_database.dart' as dbx;

import '../data/test_database.dart';

void main() {
  late dbx.AppDatabase db;
  late CloudBackupService backup;
  late List<Map<String, dynamic>> operacoesEnviadas;

  setUp(() async {
    db = createTestDatabase();
    backup = CloudBackupService(db);
    operacoesEnviadas = [];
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

  /// Captura as operações enviadas e responde o `synced` informado.
  void servidorAceita(List<Map<String, dynamic>> Function(List<Map<String, dynamic>>) resposta) {
    CloudSyncService().setClientForTesting(
      MockClient((requisicao) async {
        final corpo = jsonDecode(requisicao.body) as Map<String, dynamic>;
        operacoesEnviadas = (corpo['operations'] as List).cast<Map<String, dynamic>>();
        return http.Response(
          jsonEncode({
            'success': true,
            'data': {
              'synced': resposta(operacoesEnviadas),
              'conflicts': [],
              'server_timestamp': DateTime.now().toIso8601String(),
            },
          }),
          200,
        );
      }),
    );
  }

  List<Map<String, dynamic>> tudoOk(List<Map<String, dynamic>> ops) =>
      ops.map((o) => {'local_id': o['id'], 'server_id': o['id'], 'status': 'ok'}).toList();

  Future<void> gravarSessao(String id, {bool sincronizada = false}) async {
    await db.into(db.workoutSessions).insert(
          dbx.WorkoutSessionsCompanion.insert(
            id: id,
            userId: 'local',
            name: 'Treino $id',
            startedAt: DateTime(2026, 5, 1),
            isSynced: Value(sincronizada),
          ),
        );
    await db.into(db.workoutSessionExercises).insert(
          dbx.WorkoutSessionExercisesCompanion.insert(
            id: 'wse_$id',
            sessionId: id,
            exerciseId: 'ex_1',
            orderIndex: 0,
            weightKg: const Value(60.0),
            reps: const Value(10),
            sets: const Value(3),
          ),
        );
  }

  Future<bool> estaSincronizada(String id) async {
    final linha = await (db.select(db.workoutSessions)..where((t) => t.id.equals(id))).getSingle();
    return linha.isSynced;
  }

  test('envia só a sessão pendente e a marca como sincronizada', () async {
    await gravarSessao('ws_pendente');
    await gravarSessao('ws_ja_enviada', sincronizada: true);
    servidorAceita(tudoOk);

    final resultado = await backup.enviarPendentes();

    final envio = resultado.getOrElse(() => throw StateError('esperava sucesso'));
    expect(envio.enviadas, 1);
    expect(envio.recusadas, 0);

    final idsEnviados = operacoesEnviadas
        .where((o) => o['entity'] == 'workout_session')
        .map((o) => o['id'])
        .toList();
    expect(idsEnviados, ['ws_pendente'], reason: 'sessão já sincronizada não pode ser reenviada');
    expect(await estaSincronizada('ws_pendente'), isTrue);
  });

  test('sessão recusada pelo servidor continua pendente', () async {
    await gravarSessao('ws_a');
    await gravarSessao('ws_b');
    servidorAceita(
      (ops) => ops
          .map((o) => {
                'local_id': o['id'],
                'server_id': o['id'],
                'status': o['id'] == 'ws_b' ? 'error' : 'ok',
              })
          .toList(),
    );

    final envio = (await backup.enviarPendentes()).getOrElse(() => throw StateError('esperava sucesso'));

    expect(envio.enviadas, 1);
    expect(envio.recusadas, 1);
    expect(await estaSincronizada('ws_a'), isTrue);
    expect(
      await estaSincronizada('ws_b'),
      isFalse,
      reason: 'marcar o recusado como enviado o perderia para sempre — nunca mais seria tentado',
    );
  });

  test('exercícios da sessão vão junto', () async {
    await gravarSessao('ws_1');
    servidorAceita(tudoOk);

    await backup.enviarPendentes();

    final sessao = operacoesEnviadas.firstWhere((o) => o['entity'] == 'workout_session');
    final exercicios = (sessao['data'] as Map<String, dynamic>)['exercises'] as List;
    expect(exercicios, hasLength(1));
    expect((exercicios.first as Map<String, dynamic>)['exercise_id'], 'ex_1');
  });

  test('aparelho sem sequência gravada não envia streak zerada', () async {
    await gravarSessao('ws_1');
    servidorAceita(tudoOk);

    await backup.enviarPendentes();

    expect(
      operacoesEnviadas.where((o) => o['entity'] == 'streak'),
      isEmpty,
      reason: 'streak zerada sobrescreveria na nuvem a sequência de quem treina há semanas',
    );
    expect(operacoesEnviadas.where((o) => o['entity'] == 'user_level'), isEmpty);
  });

  test('sequência e nível locais são enviados quando existem', () async {
    await gravarSessao('ws_1');
    await db.into(db.streaks).insert(
          dbx.StreaksCompanion.insert(
            id: 'st_1',
            userId: 'local',
            currentStreak: const Value(4),
            longestStreak: const Value(9),
          ),
        );
    await db.into(db.userLevels).insert(
          dbx.UserLevelsCompanion.insert(
            id: 'lv_1',
            userId: 'local',
            level: const Value(3),
            xp: const Value(450),
          ),
        );
    servidorAceita(tudoOk);

    await backup.enviarPendentes();

    final streak = operacoesEnviadas.firstWhere((o) => o['entity'] == 'streak');
    expect((streak['data'] as Map<String, dynamic>)['current_streak'], 4);
    final nivel = operacoesEnviadas.firstWhere((o) => o['entity'] == 'user_level');
    expect((nivel['data'] as Map<String, dynamic>)['xp'], 450);
  });

  test('modelos de treino sobem inteiros, com os exercícios', () async {
    await db.into(db.workoutTemplates).insert(
          dbx.WorkoutTemplatesCompanion.insert(id: 'tpl_1', userId: 'local', name: 'Peito'),
        );
    await db.into(db.workoutTemplateExercises).insert(
          dbx.WorkoutTemplateExercisesCompanion.insert(
            id: 'tplex_1',
            templateId: 'tpl_1',
            exerciseId: 'ex_9',
            orderIndex: 0,
          ),
        );
    servidorAceita(tudoOk);

    final envio = (await backup.enviarPendentes()).getOrElse(() => throw StateError('esperava sucesso'));

    expect(envio.modelos, 1);
    final modelo = operacoesEnviadas.firstWhere((o) => o['entity'] == 'workout_template');
    expect((modelo['data'] as Map<String, dynamic>)['name'], 'Peito');
    expect((modelo['data'] as Map<String, dynamic>)['exercises'], hasLength(1));
  });

  test('falha de rede não marca nada como sincronizado', () async {
    await gravarSessao('ws_1');
    CloudSyncService().setClientForTesting(
      MockClient((_) async => http.Response('erro', 500)),
    );

    final resultado = await backup.enviarPendentes();

    expect(resultado.isLeft(), isTrue);
    expect(await estaSincronizada('ws_1'), isFalse);
  });

  test('sem premium não envia nada', () async {
    CloudSyncService().resetForTesting();
    await CloudSyncService().initialize(
      baseUrl: 'https://api.exemplo/api/v1',
      authToken: 'token-123',
      isPremium: false,
    );
    await gravarSessao('ws_1');

    final resultado = await backup.enviarPendentes();

    expect(resultado.isLeft(), isTrue);
    expect(await estaSincronizada('ws_1'), isFalse);
  });

  test('nada pendente não chama o servidor', () async {
    var chamou = false;
    CloudSyncService().setClientForTesting(
      MockClient((_) async {
        chamou = true;
        return http.Response('{}', 200);
      }),
    );

    final envio = (await backup.enviarPendentes()).getOrElse(() => throw StateError('esperava sucesso'));

    expect(chamou, isFalse);
    expect(envio.semNadaParaEnviar, isTrue);
  });
}
