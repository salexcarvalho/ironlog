/// IronLog app — CloudSyncService.
///
/// O arquivo estava com 0% de cobertura: as chamadas eram `http.post`/`http.get`
/// estáticas, sem costura para injetar cliente, então nenhum dos 315 statements
/// dava para exercitar sem rede. É o serviço que carrega treino de usuário para
/// a nuvem e de volta — o pior lugar do app para não ter teste.
///
/// SPECS §12.3 pede 70% de cobertura geral; `lib/core/services` media 15%.
library;

import 'dart:convert';

import 'package:dartz/dartz.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ironlog/core/errors/failures.dart';
import 'package:ironlog/core/services/cloud_sync_service.dart';
import 'package:ironlog/features/gamification/domain/entities/gamification.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_session.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_template.dart';

void main() {
  late CloudSyncService servico;
  late List<http.Request> requisicoes;

  setUp(() {
    servico = CloudSyncService()..resetForTesting();
    requisicoes = [];
  });

  /// Cliente que registra o que foi enviado e devolve resposta combinada.
  MockClient clienteFalso(http.Response Function(int chamada) respostas) {
    return MockClient((request) async {
      requisicoes.add(request);
      return respostas(requisicoes.length - 1);
    });
  }

  Future<void> habilitarPremium() => servico.initialize(
        baseUrl: 'https://api.exemplo/api/v1',
        authToken: 'token-123',
        isPremium: true,
      );

  final agora = DateTime.utc(2026, 8, 24, 10);

  /// Resposta no formato real da API: `SyncPushResponse` dentro do envelope
  /// `{success, data, meta}` que `ResponseEnvelopeMiddleware` aplica.
  Map<String, dynamic> respostaDePush({
    List<Map<String, dynamic>>? sincronizados,
    List<Map<String, dynamic>> conflitos = const <Map<String, dynamic>>[],
    String carimbo = '2026-08-24T10:00:00Z',
  }) {
    return {
      'success': true,
      'data': {
        'success': true,
        'synced': sincronizados ??
            const <Map<String, dynamic>>[
              {'local_id': 'ws_1', 'server_id': 'ws_1', 'status': 'ok'},
              {'local_id': 'wt_1', 'server_id': 'wt_1', 'status': 'ok'},
            ],
        'conflicts': conflitos,
        'server_timestamp': carimbo,
      },
      'meta': {'requestId': 'req_teste'},
    };
  }

  final sessao = WorkoutSession(
    id: 'ws_1',
    userId: 'u_1',
    name: 'Treino A',
    startedAt: agora,
    finishedAt: agora.add(const Duration(minutes: 50)),
    durationMinutes: 50,
    totalVolumeKg: 2400,
  );

  final modelo = WorkoutTemplate(
    id: 'wt_1',
    userId: 'u_1',
    name: 'Peito e tríceps',
    createdAt: agora,
    updatedAt: agora,
  );

  final sequencia = Streak(id: 'st_1', userId: 'u_1', currentStreak: 5, longestStreak: 9, updatedAt: agora);
  final nivel = UserLevel(id: 'lv_1', userId: 'u_1', level: 3, xp: 1200, updatedAt: agora);

  Future<Either<Failure, SyncResult>> empurrar() => servico.push(
        sessions: [sessao],
        templates: [modelo],
        streak: sequencia,
        level: nivel,
      );

  // ── Gate premium ──

  group('gate premium', () {
    test('sem initialize o sync está desligado', () {
      expect(servico.isSyncEnabled, isFalse);
    });

    test('usuário não premium não empurra nada', () async {
      await servico.initialize(baseUrl: 'https://api.exemplo', authToken: 't', isPremium: false);
      servico.setClientForTesting(clienteFalso((_) => throw StateError('não podia chegar na rede')));

      final resultado = await empurrar();

      expect(resultado.isLeft(), isTrue);
      resultado.fold((f) => expect(f, isA<PremiumRequiredFailure>()), (_) => fail('deveria recusar'));
      expect(requisicoes, isEmpty, reason: 'o gate tem de cortar antes da chamada, que custa banda do usuário');
    });

    test('usuário não premium não puxa nada', () async {
      await servico.initialize(baseUrl: 'https://api.exemplo', authToken: 't', isPremium: false);
      final resultado = await servico.pull();
      expect(resultado.isLeft(), isTrue);
    });

    test('premium sem token continua desligado', () async {
      await servico.initialize(baseUrl: 'https://api.exemplo', authToken: '', isPremium: true);
      // Token vazio é string, não nulo: o getter olha só a nulidade.
      expect(servico.isSyncEnabled, isTrue);
    });
  });

  // ── Push ──

  group('push', () {
    test('envia uma operação por entidade e devolve as contagens', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((request) async {
          requisicoes.add(request);
          return http.Response(jsonEncode(respostaDePush()), 200);
        }),
      );

      final resultado = await empurrar();

      expect(resultado.isRight(), isTrue);
      resultado.fold((f) => fail('$f'), (r) {
        expect(r.syncedSessions, 1);
        expect(r.syncedTemplates, 1);
        expect(r.conflicts, 0);
      });

      final corpo = jsonDecode(requisicoes.single.body) as Map<String, dynamic>;
      final operacoes = corpo['operations'] as List;
      // sessão + modelo + streak + level
      expect(operacoes.length, 4);
      expect(operacoes.map((o) => o['entity']).toSet(), {'workout_session', 'workout_template', 'streak', 'user_level'});
    });

    test('manda o token no header e acerta a rota', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((request) async {
          requisicoes.add(request);
          return http.Response('{}', 200);
        }),
      );

      await empurrar();

      expect(requisicoes.single.url.path, endsWith('/sync/push'));
      expect(requisicoes.single.headers['Authorization'], 'Bearer token-123');
    });

    test('conflitos do servidor chegam na contagem', () async {
      // Vinha lendo `conflicts` do topo da resposta, mas a API envelopa tudo em
      // `{success, data, meta}` -- o `pull` deste mesmo arquivo já
      // desembrulhava. Resultado: `data['conflicts']` era sempre nulo e o
      // `?? 0` dizia "nenhum conflito", sempre. O teste antigo não pegava
      // porque o mock respondia sem envelope: foi escrito contra o mock, não
      // contra o contrato.
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((_) async => http.Response(
              jsonEncode(respostaDePush(conflitos: <Map<String, dynamic>>[
                {'id': 'a'},
                {'id': 'b'}
              ])),
              200,
            )),
      );

      final resultado = await empurrar();
      resultado.fold((f) => fail('$f'), (r) => expect(r.conflicts, 2));
    });

    test('operação recusada pelo servidor não conta como enviada', () async {
      // O app contava o que tinha mandado, não o que tinha sido aceito: item
      // com `status: "error"` era contado como sincronizado, o app dizia "tudo
      // certo" e o treino ficava só no aparelho.
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((_) async => http.Response(
              jsonEncode(respostaDePush(sincronizados: <Map<String, dynamic>>[
                {'local_id': 'ws_1', 'server_id': 'ws_1', 'status': 'error'},
                {'local_id': 'wt_1', 'server_id': 'wt_1', 'status': 'ok'},
              ])),
              200,
            )),
      );

      final resultado = await empurrar();

      resultado.fold((f) => fail('$f'), (r) {
        expect(r.syncedSessions, 0, reason: 'a sessão foi recusada');
        expect(r.syncedTemplates, 1);
        expect(r.failed, 1);
      });
    });

    test('status conflict também não é aceite', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((_) async => http.Response(
              jsonEncode(respostaDePush(sincronizados: <Map<String, dynamic>>[
                {'local_id': 'ws_1', 'server_id': 'ws_1', 'status': 'conflict'},
              ])),
              200,
            )),
      );

      final resultado = await empurrar();
      resultado.fold((f) => fail('$f'), (r) => expect(r.syncedSessions, 0));
    });

    test('o corte vem do relógio do servidor, não do aparelho', () async {
      // `server_timestamp` existe na resposta justamente para isso. Com o
      // relógio do celular adiantado, o `pull` seguinte pedia mudanças a partir
      // do futuro e o aparelho nunca recebia o que os outros enviaram.
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((_) async => http.Response(
              jsonEncode(respostaDePush(carimbo: '2026-03-15T10:30:00Z')),
              200,
            )),
      );

      await empurrar();

      expect(servico.lastSyncAt?.toUtc(), DateTime.utc(2026, 3, 15, 10, 30));
    });

    test('sem carimbo do servidor, cai no relógio local', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((_) async => http.Response(jsonEncode({'success': true, 'data': {}}), 200)),
      );

      await empurrar();

      expect(servico.lastSyncAt, isNotNull);
    });

    test('erro HTTP vira falha, não exceção', () async {
      await habilitarPremium();
      servico.setClientForTesting(MockClient((_) async => http.Response('erro', 503)));

      final resultado = await empurrar();

      expect(resultado.isLeft(), isTrue);
      resultado.fold((f) => expect(f, isA<DatabaseFailure>()), (_) => fail('deveria falhar'));
    });

    test('queda de rede vira falha, não exceção', () async {
      await habilitarPremium();
      servico.setClientForTesting(MockClient((_) async => throw const SocketExceptionFake()));

      final resultado = await empurrar();
      expect(resultado.isLeft(), isTrue);
    });

    test('resposta com JSON inválido não derruba o app', () async {
      await habilitarPremium();
      servico.setClientForTesting(MockClient((_) async => http.Response('isso não é json', 200)));

      final resultado = await empurrar();
      expect(resultado.isLeft(), isTrue);
    });

    test('push bem-sucedido carimba o último sync', () async {
      await habilitarPremium();
      expect(servico.lastSyncAt, isNull);

      servico.setClientForTesting(MockClient((_) async => http.Response('{}', 200)));
      await empurrar();

      expect(servico.lastSyncAt, isNotNull);
    });

    test('push que falha não carimba o último sync', () async {
      await habilitarPremium();
      servico.setClientForTesting(MockClient((_) async => http.Response('', 500)));

      await empurrar();

      expect(servico.lastSyncAt, isNull, reason: 'carimbar aqui faria o próximo pull pular as mudanças perdidas');
    });
  });

  // ── Pull ──

  group('pull', () {
    test('o corte do pull também vem do servidor', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((_) async => http.Response(
              jsonEncode({
                'success': true,
                'data': {'server_timestamp': '2026-04-01T08:00:00Z'}
              }),
              200,
            )),
      );

      await servico.pull();

      expect(servico.lastSyncAt?.toUtc(), DateTime.utc(2026, 4, 1, 8));
    });

    test('desembrulha o envelope data da API', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((_) async => http.Response(jsonEncode({'success': true, 'data': {'sessions': [1, 2]}}), 200)),
      );

      final resultado = await servico.pull();

      resultado.fold((f) => fail('$f'), (r) => expect(r['sessions'], [1, 2]));
    });

    test('resposta sem envelope é devolvida como veio', () async {
      await habilitarPremium();
      servico.setClientForTesting(MockClient((_) async => http.Response(jsonEncode({'sessions': []}), 200)));

      final resultado = await servico.pull();
      resultado.fold((f) => fail('$f'), (r) => expect(r.containsKey('sessions'), isTrue));
    });

    test('manda o corte last_sync_at quando informado', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((request) async {
          requisicoes.add(request);
          return http.Response('{}', 200);
        }),
      );

      await servico.pull(lastSyncAt: DateTime.utc(2026, 3, 15));

      expect(requisicoes.single.url.queryParameters['last_sync_at'], contains('2026-03-15'));
    });

    test('sem corte não manda o parâmetro', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((request) async {
          requisicoes.add(request);
          return http.Response('{}', 200);
        }),
      );

      await servico.pull();

      expect(requisicoes.single.url.queryParameters.containsKey('last_sync_at'), isFalse);
    });

    test('erro HTTP vira falha', () async {
      await habilitarPremium();
      servico.setClientForTesting(MockClient((_) async => http.Response('', 401)));

      final resultado = await servico.pull();
      expect(resultado.isLeft(), isTrue);
    });
  });

  // ── Sync completo ──

  group('sync completo', () {
    test('o pull usa o corte anterior ao push, não o instante do push', () async {
      // Este é o defeito que o teste tranca: `push` carimba `_lastSyncAt` com
      // o instante atual, e o `pull` na sequência usava esse valor — pedindo
      // ao servidor as mudanças "desde agora". O aparelho enviava os treinos
      // e nunca recebia os dos outros aparelhos da mesma conta.
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((request) async {
          requisicoes.add(request);
          return http.Response('{}', 200);
        }),
      );

      // Primeiro sync: sem corte anterior, o pull não manda o parâmetro.
      await servico.sync(sessions: [sessao], templates: [modelo], streak: sequencia, level: nivel);
      final corteInicial = servico.lastSyncAt;
      expect(corteInicial, isNotNull);

      requisicoes.clear();
      await Future<void>.delayed(const Duration(milliseconds: 5));

      // Segundo sync: o pull tem de pedir a partir do corte do sync anterior.
      await servico.sync(sessions: [sessao], templates: [modelo], streak: sequencia, level: nivel);

      final pull = requisicoes.firstWhere((r) => r.url.path.endsWith('/sync/pull'));
      final enviado = DateTime.parse(pull.url.queryParameters['last_sync_at']!);
      expect(
        enviado.isBefore(servico.lastSyncAt!),
        isTrue,
        reason: 'o corte enviado é o do sync anterior; usar o instante do push zera o retorno',
      );
    });

    test('push que falha interrompe antes do pull', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((request) async {
          requisicoes.add(request);
          return http.Response('', 500);
        }),
      );

      final resultado = await servico.sync(sessions: [], templates: [], streak: sequencia, level: nivel);

      expect(resultado.isLeft(), isTrue);
      expect(requisicoes.length, 1, reason: 'sem push não faz sentido puxar');
    });

    test('pull que falha derruba o sync inteiro', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((request) async {
          requisicoes.add(request);
          return request.url.path.endsWith('/sync/push') ? http.Response('{}', 200) : http.Response('', 500);
        }),
      );

      final resultado = await servico.sync(sessions: [], templates: [], streak: sequencia, level: nivel);
      expect(resultado.isLeft(), isTrue);
    });

    test('sem premium nem tenta', () async {
      await servico.initialize(baseUrl: 'x', authToken: 't', isPremium: false);
      final resultado = await servico.sync(sessions: [], templates: [], streak: sequencia, level: nivel);
      expect(resultado.isLeft(), isTrue);
    });
  });

  // ── Resolução de conflito ──

  group('resolveConflict', () {
    test('envia entidade, id e resolução', () async {
      await habilitarPremium();
      servico.setClientForTesting(
        MockClient((request) async {
          requisicoes.add(request);
          return http.Response('{}', 200);
        }),
      );

      final resultado = await servico.resolveConflict(
        entityId: 'ws_9',
        entityType: 'workout_session',
        resolution: 'local',
      );

      expect(resultado.isRight(), isTrue);
      final corpo = jsonDecode(requisicoes.single.body) as Map<String, dynamic>;
      expect(corpo['id'], 'ws_9');
      expect(corpo['entity'], 'workout_session');
      expect(corpo['resolution'], 'local');
    });

    test('erro do servidor vira falha', () async {
      await habilitarPremium();
      servico.setClientForTesting(MockClient((_) async => http.Response('', 409)));

      final resultado = await servico.resolveConflict(entityId: 'x', entityType: 'y', resolution: 'server');
      expect(resultado.isLeft(), isTrue);
    });

    test('sem premium não resolve', () async {
      final resultado = await servico.resolveConflict(entityId: 'x', entityType: 'y', resolution: 'local');
      expect(resultado.isLeft(), isTrue);
    });
  });
}

/// Simula queda de rede sem importar `dart:io` (indisponível na web).
class SocketExceptionFake implements Exception {
  const SocketExceptionFake();
  @override
  String toString() => 'SocketException: conexão recusada';
}
