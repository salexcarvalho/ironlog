/// IronLog app — resolução de conflito de sincronização.
///
/// O arquivo estava em 51.9% e **não é chamado de lugar nenhum**:
/// `CloudSyncService.push` recebe a lista de `conflicts` do servidor e só a
/// conta, e `resolveConflict` no serviço não tem chamador. É andaime pronto e
/// não ligado — a mesma situação em que `llm_client.py` estava no backend.
///
/// Testar andaime tem um motivo específico aqui: ele decide **qual dado do
/// usuário sobrevive**. Um defeito só aparece no dia em que alguém o ligar, e
/// aí já estará apagando treino de gente real. A auditoria achou um: o merge
/// de sequência ficava com o maior `current_streak`, o que a tornava
/// inquebrável e contradizia a regra do servidor.
library;

import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/core/errors/failures.dart';
import 'package:ironlog/core/services/sync_conflict_resolver.dart';

void main() {
  final resolver = SyncConflictResolver();

  final maisVelho = DateTime.utc(2026, 8, 20, 10);
  final maisNovo = DateTime.utc(2026, 8, 24, 10);

  SyncConflict conflito({
    String tipo = 'workout_session',
    required Map<String, dynamic> local,
    required Map<String, dynamic> servidor,
    bool localMaisNovo = true,
  }) =>
      SyncConflict(
        entityId: 'e_1',
        entityType: tipo,
        localData: local,
        serverData: servidor,
        localTimestamp: localMaisNovo ? maisNovo : maisVelho,
        serverTimestamp: localMaisNovo ? maisVelho : maisNovo,
      );

  Map<String, dynamic> resolvido(SyncConflict c, ConflictResolution e) =>
      resolver.resolve(c, e).getOrElse(() => throw StateError('esperava Right'));

  // ── Comparação de instantes ──

  group('SyncConflict', () {
    test('sabe qual lado é mais novo', () {
      final c = conflito(local: const {}, servidor: const {});

      expect(c.isLocalNewer, isTrue);
      expect(c.isServerNewer, isFalse);
    });

    test('empate não elege nenhum lado como mais novo', () {
      // Importa: com empate o merge fica com o servidor, que é o
      // desempate conservador.
      const dados = <String, dynamic>{};
      final c = SyncConflict(
        entityId: 'e',
        entityType: 'x',
        localData: dados,
        serverData: dados,
        localTimestamp: maisNovo,
        serverTimestamp: maisNovo,
      );

      expect(c.isLocalNewer, isFalse);
      expect(c.isServerNewer, isFalse);
    });
  });

  // ── Estratégias diretas ──

  group('estratégias diretas', () {
    final c = conflito(
      local: const {'name': 'local'},
      servidor: const {'name': 'servidor'},
    );

    test('useLocal devolve o dado local intacto', () {
      expect(resolvido(c, ConflictResolution.useLocal)['name'], 'local');
    });

    test('useServer devolve o dado do servidor intacto', () {
      expect(resolvido(c, ConflictResolution.useServer)['name'], 'servidor');
    });

    test('manual recusa em vez de escolher sozinho', () {
      // É o ponto: quando o usuário tem de decidir, resolver por conta
      // própria apagaria a escolha dele.
      final resultado = resolver.resolve(c, ConflictResolution.manual);

      expect(resultado.isLeft(), isTrue);
      resultado.fold((f) => expect(f, isA<ValidationFailure>()), (_) => fail('não podia resolver'));
    });
  });

  // ── Merge genérico ──

  group('merge de entidade desconhecida', () {
    test('o lado mais novo sobrepõe o mais velho', () {
      final r = resolvido(
        conflito(tipo: 'coisa_nova', local: const {'a': 'local'}, servidor: const {'a': 'servidor'}),
        ConflictResolution.merge,
      );

      expect(r['a'], 'local');
    });

    test('lado mais velho não sobrepõe', () {
      final r = resolvido(
        conflito(
          tipo: 'coisa_nova',
          local: const {'a': 'local'},
          servidor: const {'a': 'servidor'},
          localMaisNovo: false,
        ),
        ConflictResolution.merge,
      );

      expect(r['a'], 'servidor');
    });

    test('campos exclusivos dos dois lados sobrevivem', () {
      final r = resolvido(
        conflito(tipo: 'coisa_nova', local: const {'so_local': 1}, servidor: const {'so_servidor': 2}),
        ConflictResolution.merge,
      );

      expect(r['so_local'], 1);
      expect(r['so_servidor'], 2);
    });
  });

  // ── Merge de sessão de treino ──

  group('merge de workout_session', () {
    test('fica com a lista de exercícios mais completa', () {
      // Perder série registrada é perda de dado do usuário; a lista maior é
      // a aposta certa mesmo quando vem do lado mais velho.
      final r = resolvido(
        conflito(
          local: const {
            'exercises': [1, 2, 3],
          },
          servidor: const {
            'exercises': [1],
          },
        ),
        ConflictResolution.merge,
      );

      expect((r['exercises'] as List).length, 3);
    });

    test('lista do servidor vence quando é a maior', () {
      final r = resolvido(
        conflito(
          local: const {
            'exercises': [1],
          },
          servidor: const {
            'exercises': [1, 2, 3, 4],
          },
        ),
        ConflictResolution.merge,
      );

      expect((r['exercises'] as List).length, 4);
    });

    test('fica com o volume maior', () {
      final r = resolvido(
        conflito(
          local: const {'total_volume_kg': 1000},
          servidor: const {'total_volume_kg': 2500},
        ),
        ConflictResolution.merge,
      );

      expect(r['total_volume_kg'], 2500.0);
    });

    test('campos ausentes contam como zero em vez de estourar', () {
      final r = resolvido(
        conflito(local: const {}, servidor: const {}),
        ConflictResolution.merge,
      );

      expect(r['total_volume_kg'], 0.0);
    });

    test('volume inteiro do servidor vira double sem quebrar', () {
      // JSON entrega int quando o valor é redondo; o campo é real.
      final r = resolvido(
        conflito(local: const {'total_volume_kg': 10}, servidor: const {'total_volume_kg': 20}),
        ConflictResolution.merge,
      );

      expect(r['total_volume_kg'], isA<double>());
    });
  });

  // ── Merge de modelo ──

  group('merge de workout_template', () {
    test('a lista de exercícios segue o lado mais recente', () {
      // Diferente da sessão: aqui remover exercício é edição intencional do
      // usuário, então a lista menor e mais nova tem de vencer.
      final r = resolvido(
        conflito(
          tipo: 'workout_template',
          local: const {
            'exercises': [1],
          },
          servidor: const {
            'exercises': [1, 2, 3],
          },
        ),
        ConflictResolution.merge,
      );

      expect((r['exercises'] as List).length, 1, reason: 'apagar exercício do modelo é intencional');
    });

    test('lado mais velho não impõe sua lista', () {
      final r = resolvido(
        conflito(
          tipo: 'workout_template',
          local: const {
            'exercises': [1, 2, 3],
          },
          servidor: const {
            'exercises': [9],
          },
          localMaisNovo: false,
        ),
        ConflictResolution.merge,
      );

      expect(r['exercises'], [9]);
    });
  });

  // ── Merge de sequência ──

  group('merge de streak', () {
    test('a sequência atual segue o lado mais recente, não o maior', () {
      // Este era o defeito: ficar com o maior tornava a sequência
      // inquebrável — quem perdesse um dia continuaria exibindo o valor
      // antigo para sempre, porque o correto (menor) nunca ganharia.
      final r = resolvido(
        conflito(
          tipo: 'streak',
          local: const {'current_streak': 1, 'longest_streak': 30},
          servidor: const {'current_streak': 30, 'longest_streak': 30},
        ),
        ConflictResolution.merge,
      );

      expect(r['current_streak'], 1, reason: 'perder um dia tem de valer');
    });

    test('a sequência atual sobe quando o lado novo é maior', () {
      final r = resolvido(
        conflito(
          tipo: 'streak',
          local: const {'current_streak': 12, 'longest_streak': 12},
          servidor: const {'current_streak': 5, 'longest_streak': 12},
        ),
        ConflictResolution.merge,
      );

      expect(r['current_streak'], 12);
    });

    test('o recorde nunca diminui', () {
      final r = resolvido(
        conflito(
          tipo: 'streak',
          local: const {'current_streak': 2, 'longest_streak': 3},
          servidor: const {'current_streak': 2, 'longest_streak': 40},
        ),
        ConflictResolution.merge,
      );

      expect(r['longest_streak'], 40);
    });

    test('o recorde acompanha uma sequência em curso que o ultrapassou', () {
      final r = resolvido(
        conflito(
          tipo: 'streak',
          local: const {'current_streak': 50, 'longest_streak': 10},
          servidor: const {'current_streak': 49, 'longest_streak': 10},
        ),
        ConflictResolution.merge,
      );

      expect(r['longest_streak'], 50, reason: 'a sequência em curso já é o novo recorde');
    });

    test('campos ausentes contam como zero', () {
      final r = resolvido(
        conflito(tipo: 'streak', local: const {}, servidor: const {}),
        ConflictResolution.merge,
      );

      expect(r['current_streak'], 0);
      expect(r['longest_streak'], 0);
    });
  });

  // ── Lote ──

  group('resolveBatch', () {
    test('resolve todos e preserva a ordem', () async {
      final resultado = await resolver.resolveBatch(
        [
          conflito(local: const {'i': 1}, servidor: const {'i': 9}),
          conflito(local: const {'i': 2}, servidor: const {'i': 9}),
        ],
        ConflictResolution.useLocal,
      );

      final lista = resultado.getOrElse(() => throw StateError('esperava Right'));
      expect(lista.map((m) => m['i']), [1, 2]);
    });

    test('lista vazia devolve lista vazia, não erro', () async {
      final resultado = await resolver.resolveBatch(const [], ConflictResolution.merge);

      expect(resultado.getOrElse(() => throw StateError('esperava Right')), isEmpty);
    });

    test('um conflito que exige decisão manual aborta o lote', () async {
      // Resolver os demais e deixar um pendente daria um estado meio
      // aplicado, que é o pior resultado possível numa sincronização.
      final resultado = await resolver.resolveBatch(
        [conflito(local: const {}, servidor: const {})],
        ConflictResolution.manual,
      );

      expect(resultado.isLeft(), isTrue);
    });
  });
}
