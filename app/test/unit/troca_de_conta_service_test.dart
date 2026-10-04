/// IronLog app — Troca de conta no mesmo aparelho.
///
/// O `_logout()` da tela de perfil limpa a sessão guardada e o provider de
/// autenticação, e não toca no banco local. Quem entrasse em seguida no mesmo
/// aparelho encontrava o histórico, a sequência, o nível e as conquistas de
/// quem tinha saído.
///
/// Enquanto o app não enviava nada para a nuvem isso já era exibição indevida
/// de dado pessoal. Depois que o envio foi ligado ficou pior: as sessões da
/// primeira pessoa continuam marcadas como pendentes, e o primeiro backup da
/// segunda sobe os treinos da primeira para a conta dela.
library;

import 'package:drift/drift.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/core/services/troca_de_conta_service.dart';
import 'package:ironlog/core/utils/local_storage.dart';
import 'package:ironlog/shared/database/app_database.dart' as dbx;
import 'package:shared_preferences/shared_preferences.dart';

import '../data/test_database.dart';

void main() {
  late dbx.AppDatabase db;
  late TrocaDeContaService servico;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await LocalStorage.init();
    db = createTestDatabase();
    servico = TrocaDeContaService(db);
  });

  tearDown(() async {
    await db.close();
  });

  Future<void> gravarDadosDe(String quem) async {
    await db.into(db.workoutSessions).insert(
          dbx.WorkoutSessionsCompanion.insert(
            id: 'ws_$quem',
            userId: quem,
            name: 'Treino de $quem',
            startedAt: DateTime(2026, 5),
          ),
        );
    await db.into(db.streaks).insert(
          dbx.StreaksCompanion.insert(id: 'st_$quem', userId: quem, currentStreak: const Value(9)),
        );
    await db.into(db.userLevels).insert(
          dbx.UserLevelsCompanion.insert(id: 'lv_$quem', userId: quem, xp: const Value(700)),
        );
    await db.into(db.userAchievements).insert(
          dbx.UserAchievementsCompanion.insert(
            id: 'ua_$quem',
            userId: quem,
            achievementId: 'ach_first_step',
          ),
        );
  }

  Future<int> quantosTreinos() async => (await db.select(db.workoutSessions).get()).length;

  test('quem entra não herda os dados de quem saiu', () async {
    await servico.aoEntrar('usuario_a');
    await gravarDadosDe('usuario_a');

    final limpou = await servico.aoEntrar('usuario_b');

    expect(limpou, isTrue);
    expect(await quantosTreinos(), 0, reason: 'o treino de A subiria para a conta de B no primeiro backup');
    expect(await db.select(db.streaks).get(), isEmpty);
    expect(await db.select(db.userLevels).get(), isEmpty);
    expect(await db.select(db.userAchievements).get(), isEmpty);
  });

  test('o mesmo usuário entrando de novo não perde nada', () async {
    await servico.aoEntrar('usuario_a');
    await gravarDadosDe('usuario_a');

    final limpou = await servico.aoEntrar('usuario_a');

    expect(limpou, isFalse);
    expect(await quantosTreinos(), 1);
  });

  test('quem usou offline e só então criou conta mantém o histórico', () async {
    await gravarDadosDe('local');

    final limpou = await servico.aoEntrar('usuario_novo');

    expect(limpou, isFalse, reason: 'sem dono anterior, o histórico é de quem acabou de criar a conta');
    expect(await quantosTreinos(), 1);
  });

  test('o dono registrado sobrevive ao logout', () async {
    await servico.aoEntrar('usuario_a');

    // O logout apaga a sessão, inclusive `authUserId`.
    await LocalStorage.remove(StorageKeys.authUserId);

    expect(
      LocalStorage.getString(StorageKeys.localDataOwnerId),
      'usuario_a',
      reason: 'sem essa chave a troca de conta passa despercebida logo depois do logout',
    );
  });

  test('catálogos não são apagados junto', () async {
    await db.seedAchievements();
    await db.seedMuscleGroups();
    await servico.aoEntrar('usuario_a');
    await gravarDadosDe('usuario_a');

    await servico.aoEntrar('usuario_b');

    expect(await db.select(db.achievements).get(), isNotEmpty, reason: 'catálogo é igual para todo mundo');
    expect(await db.select(db.muscleGroups).get(), isNotEmpty);
  });

  test('id vazio não dispara limpeza', () async {
    await servico.aoEntrar('usuario_a');
    await gravarDadosDe('usuario_a');

    expect(await servico.aoEntrar(''), isFalse);
    expect(await quantosTreinos(), 1);
  });
}
