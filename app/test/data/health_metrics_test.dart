/// IronLog app — métricas diárias de saúde (passos e calorias).
///
/// `health_sync_service.dart` estava em 2.6% de cobertura. A parte que fala com
/// Apple Health / Health Connect depende do aparelho, mas a que grava e lê do
/// banco local é pura — e é onde mora a regra de quem enxerga o quê.
///
/// `HealthSyncScreen._currentUserId()` devolve **null quando o usuário está
/// deslogado**, e passa esse null adiante. O que acontece a partir daí é o que
/// este arquivo verifica.
library;

import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/core/services/health_sync_service.dart';
import 'package:ironlog/shared/database/app_database.dart' as dbx;

import 'test_database.dart';

void main() {
  late dbx.AppDatabase db;
  late HealthSyncService servico;

  final hoje = DateTime.now();

  setUp(() {
    db = createTestDatabase();
    servico = HealthSyncService(db);
  });

  tearDown(() => db.close());

  Future<void> gravar({
    required int passos,
    double calorias = 100,
    String? userId,
    DateTime? quando,
  }) =>
      db.upsertHealthDailyMetric(
        date: quando ?? hoje,
        steps: passos,
        activeEnergyKcal: calorias,
        source: 'teste',
        userId: userId,
      );

  // ── Upsert do dia ──

  group('gravação diária', () {
    test('sincronizar duas vezes no mesmo dia atualiza em vez de duplicar', () async {
      // O usuário aperta "sincronizar" mais de uma vez por dia; cada toque não
      // pode virar uma linha nova.
      await gravar(passos: 3000, userId: 'usr_1');
      await gravar(passos: 8000, userId: 'usr_1');

      final linhas = await db.select(db.healthDailyMetrics).get();
      expect(linhas.length, 1);
      expect(linhas.single.steps, 8000);
    });

    test('dias diferentes viram linhas diferentes', () async {
      await gravar(passos: 3000, userId: 'usr_1');
      await gravar(passos: 5000, userId: 'usr_1', quando: hoje.subtract(const Duration(days: 1)));

      expect((await db.select(db.healthDailyMetrics).get()).length, 2);
    });

    test('a hora do dia não separa as linhas', () async {
      final manha = DateTime(hoje.year, hoje.month, hoje.day, 7);
      final noite = DateTime(hoje.year, hoje.month, hoje.day, 22);

      await gravar(passos: 2000, userId: 'usr_1', quando: manha);
      await gravar(passos: 9000, userId: 'usr_1', quando: noite);

      final linhas = await db.select(db.healthDailyMetrics).get();
      expect(linhas.length, 1, reason: 'a métrica é do dia, não do instante');
      expect(linhas.single.steps, 9000);
    });

    test('usuários diferentes têm linhas separadas no mesmo dia', () async {
      await gravar(passos: 3000, userId: 'usr_1');
      await gravar(passos: 7000, userId: 'usr_2');

      expect((await db.select(db.healthDailyMetrics).get()).length, 2);
    });
  });

  // ── Leitura por usuário ──

  group('leitura do dia', () {
    test('devolve a métrica do usuário pedido', () async {
      await gravar(passos: 3000, userId: 'usr_1');
      await gravar(passos: 7000, userId: 'usr_2');

      final snapshot = await servico.loadToday(userId: 'usr_1');

      expect(snapshot!.steps, 3000);
    });

    test('sem métrica no dia devolve nulo', () async {
      expect(await servico.loadToday(userId: 'usr_1'), isNull);
    });

    test('deslogado não enxerga a métrica de quem estava logado', () async {
      // `_currentUserId()` devolve null quando não há sessão. Sem filtro por
      // usuário nulo, a consulta acha a linha do usuário logado e devolve os
      // passos dele para uma sessão anônima.
      await gravar(passos: 12000, userId: 'usr_1');

      expect(
        await servico.loadToday(),
        isNull,
        reason: 'a tela deslogada estava mostrando o passo de outra conta',
      );
    });

    test('deslogado com métrica local própria enxerga a sua', () async {
      await gravar(passos: 500);

      final snapshot = await servico.loadToday();

      expect(snapshot!.steps, 500);
    });

    test('duas contas no mesmo aparelho não derrubam a leitura anônima', () async {
      // Este era o caminho de erro: sem filtro, a consulta achava as duas
      // linhas do dia e o `getSingleOrNull` estourava — a tela mostrava erro
      // em vez de "nenhuma métrica".
      await gravar(passos: 3000, userId: 'usr_1');
      await gravar(passos: 7000, userId: 'usr_2');

      expect(await servico.loadToday(), isNull);
    });
  });

  // ── Histórico ──

  group('histórico recente', () {
    Future<void> plantarDias(int quantos, {String? userId, int passosBase = 1000}) async {
      for (var i = 0; i < quantos; i++) {
        await gravar(
          passos: passosBase + i,
          userId: userId,
          quando: hoje.subtract(Duration(days: i)),
        );
      }
    }

    test('vem do dia mais recente para o mais antigo', () async {
      await plantarDias(3, userId: 'usr_1');

      final lista = await servico.recent(userId: 'usr_1');

      expect(lista.first.day.isAfter(lista.last.day), isTrue);
    });

    test('respeita o limite pedido', () async {
      await plantarDias(10, userId: 'usr_1');

      expect((await servico.recent(limit: 4, userId: 'usr_1')).length, 4);
    });

    test('não mistura o histórico de duas contas', () async {
      await plantarDias(3, userId: 'usr_1');
      await plantarDias(3, userId: 'usr_2', passosBase: 9000);

      final lista = await servico.recent(userId: 'usr_1');

      expect(lista.length, 3);
      expect(lista.every((s) => s.steps < 9000), isTrue, reason: 'apareceu passo da outra conta');
    });

    test('deslogado não recebe o histórico de quem estava logado', () async {
      await plantarDias(3, userId: 'usr_1');

      expect(await servico.recent(), isEmpty);
    });

    test('sem histórico devolve lista vazia, não erro', () async {
      expect(await servico.recent(userId: 'usr_1'), isEmpty);
    });
  });

  // ── Snapshot ──

  test('o snapshot carrega o que foi gravado', () async {
    await gravar(passos: 8432, calorias: 512.5, userId: 'usr_1');

    final snapshot = await servico.loadToday(userId: 'usr_1');

    expect(snapshot!.steps, 8432);
    expect(snapshot.activeEnergyKcal, 512.5);
    expect(snapshot.source, 'teste');
    expect(snapshot.day.hour, 0, reason: 'a métrica é do dia, então a hora é zerada');
  });
}
