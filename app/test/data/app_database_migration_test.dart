/// IronLog app — migração do banco local.
///
/// `onUpgrade` v1→v4 roda no aparelho de **todo usuário que atualiza o app** e
/// nunca foi exercitada: `createTestDatabase()` sempre passa por `onCreate`,
/// que é o caminho da instalação nova. O caminho da atualização — o que mexe
/// em dado já existente — não tinha teste nenhum.
///
/// O risco concreto é divergência de schema: instalação nova e instalação
/// atualizada acabarem com tabelas diferentes. Aí o bug aparece só em quem
/// atualizou, e não reproduz na máquina de quem desenvolve.
///
/// Testar de verdade normalmente exige os snapshots do `drift_dev`, que é
/// mudança de tooling. A alternativa usada aqui: criar o banco na v4, rebaixar
/// o schema à mão desfazendo o que cada passo adiciona, marcar
/// `user_version = 1` e reabrir — o Drift então roda a migração real.
library;

import 'dart:ffi';
import 'dart:io';

import 'package:drift/drift.dart' hide isNull;
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/shared/database/app_database.dart' as dbx;
import 'package:sqlite3/open.dart';

bool _loaderConfigured = false;

void _configurarSqlite() {
  if (_loaderConfigured || !Platform.isLinux) return;
  _loaderConfigured = true;
  open.overrideFor(OperatingSystem.linux, () {
    for (final candidato in const ['libsqlite3.so', 'libsqlite3.so.0', '/usr/lib/x86_64-linux-gnu/libsqlite3.so.0']) {
      try {
        return DynamicLibrary.open(candidato);
      } on ArgumentError {
        continue;
      }
    }
    return DynamicLibrary.open('libsqlite3.so');
  });
}

void main() {
  late Directory pasta;
  late File arquivo;

  setUp(() async {
    _configurarSqlite();
    pasta = await Directory.systemTemp.createTemp('ironlog_migracao_');
    arquivo = File('${pasta.path}/app.db');
  });

  tearDown(() async {
    if (pasta.existsSync()) await pasta.delete(recursive: true);
  });

  dbx.AppDatabase abrir() =>
      dbx.AppDatabase.connect(DatabaseConnection(NativeDatabase(arquivo)));

  /// Desfaz no schema tudo o que a migração adiciona, e volta a marca de
  /// versão para 1. O banco fica como o de um usuário que instalou o app
  /// antes dessas mudanças.
  Future<void> rebaixarParaV1() async {
    final db = abrir();
    // Os índices saem antes das colunas que referenciam — o SQLite recusa o
    // DROP COLUMN enquanto um índice depender dela.
    await db.customStatement('DROP INDEX IF EXISTS idx_exercises_modality');
    await db.customStatement('DROP INDEX IF EXISTS idx_health_daily_metrics_date');
    // v2 criou esta tabela.
    await db.customStatement('DROP TABLE IF EXISTS health_daily_metrics');
    // v3 adicionou estas colunas.
    for (final coluna in ['modality', 'tracking_type', 'image_asset']) {
      await db.customStatement('ALTER TABLE exercises DROP COLUMN $coluna');
    }
    // v4 adicionou estas.
    for (final coluna in ['yearly_goal', 'body_weight_kg']) {
      await db.customStatement('ALTER TABLE user_profile DROP COLUMN $coluna');
    }
    await db.customStatement('PRAGMA user_version = 1');
    await db.close();
  }

  Future<List<String>> colunasDe(dbx.AppDatabase db, String tabela) async {
    final linhas = await db.customSelect('PRAGMA table_info($tabela)').get();
    return linhas.map((l) => l.data['name'].toString()).toList();
  }

  Future<bool> existeTabela(dbx.AppDatabase db, String tabela) async {
    final linha = await db
        .customSelect(
          "SELECT count(*) AS n FROM sqlite_master WHERE type='table' AND name=?",
          variables: [Variable.withString(tabela)],
        )
        .getSingle();
    return (linha.data['n'] as int) > 0;
  }

  /// Cria o banco na v4, rebaixa para v1 e devolve já migrado de volta.
  Future<dbx.AppDatabase> bancoMigradoDeV1() async {
    final novo = abrir();
    await novo.customSelect('SELECT 1').getSingle(); // força o onCreate
    await novo.close();

    await rebaixarParaV1();

    final migrado = abrir();
    await migrado.customSelect('SELECT 1').getSingle(); // força o onUpgrade
    return migrado;
  }

  // ── Convergência de schema ──

  test('a marca de versão sobe para a atual depois da migração', () async {
    final db = await bancoMigradoDeV1();
    addTearDown(db.close);

    final linha = await db.customSelect('PRAGMA user_version').getSingle();
    expect(linha.data.values.first, db.schemaVersion);
  });

  test('a migração recria a tabela que a v2 adicionou', () async {
    final db = await bancoMigradoDeV1();
    addTearDown(db.close);

    expect(await existeTabela(db, 'health_daily_metrics'), isTrue);
  });

  test('a migração recoloca as colunas que a v3 adicionou', () async {
    final db = await bancoMigradoDeV1();
    addTearDown(db.close);

    final colunas = await colunasDe(db, 'exercises');
    expect(colunas, containsAll(['modality', 'tracking_type', 'image_asset']));
  });

  test('a migração recoloca as colunas que a v4 adicionou', () async {
    final db = await bancoMigradoDeV1();
    addTearDown(db.close);

    final colunas = await colunasDe(db, 'user_profile');
    expect(colunas, containsAll(['yearly_goal', 'body_weight_kg']));
  });

  test('instalação nova e instalação atualizada terminam com o mesmo schema', () async {
    // É o defeito clássico de migração: quem instala do zero fica com um
    // schema e quem atualiza com outro. O bug então só aparece em quem
    // atualizou, e não reproduz na máquina de quem desenvolve.
    final migrado = await bancoMigradoDeV1();
    final colunasMigradas = {
      'exercises': await colunasDe(migrado, 'exercises'),
      'user_profile': await colunasDe(migrado, 'user_profile'),
      'health_daily_metrics': await colunasDe(migrado, 'health_daily_metrics'),
    };
    await migrado.close();

    final outraPasta = await Directory.systemTemp.createTemp('ironlog_novo_');
    addTearDown(() => outraPasta.delete(recursive: true));
    final novo = dbx.AppDatabase.connect(
      DatabaseConnection(NativeDatabase(File('${outraPasta.path}/app.db'))),
    );
    addTearDown(novo.close);
    await novo.customSelect('SELECT 1').getSingle();

    for (final tabela in colunasMigradas.keys) {
      // Compara o conjunto, não a ordem: `ALTER TABLE ADD COLUMN` acrescenta
      // no fim, enquanto o `onCreate` segue a ordem de declaração. A ordem
      // física não importa porque o Drift sempre nomeia as colunas — o que
      // não pode divergir é o conjunto.
      expect(
        (await colunasDe(novo, tabela)).toSet(),
        colunasMigradas[tabela]!.toSet(),
        reason: 'a tabela "$tabela" diverge entre instalação nova e atualizada',
      );
    }
  });

  // ── Dado preservado ──

  test('o treino do usuário sobrevive à migração', () async {
    // O que mais importa: atualizar o app não pode apagar histórico.
    final antes = abrir();
    await antes.into(antes.workoutSessions).insert(
          dbx.WorkoutSessionsCompanion.insert(
            id: 'ws_antigo',
            userId: 'usr_1',
            name: 'Treino de antes da migração',
            startedAt: DateTime.utc(2026, 1, 10),
            totalVolumeKg: const Value(2400),
          ),
        );
    await antes.close();

    await rebaixarParaV1();

    final depois = abrir();
    addTearDown(depois.close);
    final sessoes = await depois.select(depois.workoutSessions).get();

    expect(sessoes.single.id, 'ws_antigo');
    expect(sessoes.single.totalVolumeKg, 2400);
  });

  test('as colunas novas nascem nulas para quem já tinha perfil', () async {
    final antes = abrir();
    await antes.into(antes.userProfile).insert(
          dbx.UserProfileCompanion.insert(
            id: 'usr_1',
            name: 'Sérgio',
            createdAt: Value(DateTime.utc(2026, 2, 3)),
            updatedAt: Value(DateTime.utc(2026, 2, 3)),
          ),
        );
    await antes.close();

    await rebaixarParaV1();

    final depois = abrir();
    addTearDown(depois.close);
    final perfil = await depois.select(depois.userProfile).getSingle();

    expect(perfil.name, 'Sérgio');
    expect(perfil.bodyWeightKg, isNull, reason: 'peso não informado é nulo, não zero');
  });

  // ── Classificação de exercícios (v3) ──

  group('classificação de modalidade da v3', () {
    /// Insere um exercício sem as colunas da v3 — é o estado de quem instalou
    /// o app antes dela.
    Future<void> plantarExercicio(String id, String nome) async {
      final db = abrir();
      await db.customStatement(
        'INSERT OR REPLACE INTO exercises (id, name, muscle_group_id) VALUES (?, ?, ?)',
        [id, nome, 'mg_cardio'],
      );
      await db.close();
    }

    Future<Map<String, dynamic>> exercicio(dbx.AppDatabase db, String id) async {
      final linha = await db
          .customSelect(
            'SELECT modality, tracking_type, image_asset FROM exercises WHERE id = ?',
            variables: [Variable.withString(id)],
          )
          .getSingle();
      return linha.data;
    }

    Future<dbx.AppDatabase> migrarCom(String id, String nome) async {
      final novo = abrir();
      await novo.customSelect('SELECT 1').getSingle();
      await novo.close();

      await plantarExercicio(id, nome);
      await rebaixarParaV1();

      final db = abrir();
      await db.customSelect('SELECT 1').getSingle();
      return db;
    }

    test('corrida vira cardio com acompanhamento por distância', () async {
      final db = await migrarCom('ex_running', 'Corrida');
      addTearDown(db.close);

      final dados = await exercicio(db, 'ex_running');
      expect(dados['modality'], 'cardio');
      expect(dados['tracking_type'], 'distance');
    });

    test('pular corda vira cardio por tempo, não por distância', () async {
      final db = await migrarCom('ex_jump_rope', 'Pular Corda');
      addTearDown(db.close);

      final dados = await exercicio(db, 'ex_jump_rope');
      expect(dados['modality'], 'cardio');
      expect(dados['tracking_type'], 'time');
    });

    test('mobilidade recebe modalidade própria', () async {
      final db = await migrarCom('ex_cat_cow', 'Gato e Camelo');
      addTearDown(db.close);

      expect((await exercicio(db, 'ex_cat_cow'))['modality'], 'mobility');
    });

    test('o ícone é derivado da modalidade', () async {
      final db = await migrarCom('ex_running', 'Corrida');
      addTearDown(db.close);

      expect((await exercicio(db, 'ex_running'))['image_asset'], 'ms:monitor_heart');
    });

    test('exercício não listado cai no ícone genérico', () async {
      final db = await migrarCom('ex_qualquer_coisa', 'Exercício Novo');
      addTearDown(db.close);

      final dados = await exercicio(db, 'ex_qualquer_coisa');
      expect(dados['image_asset'], 'ms:fitness_center');
    });
  });
}
