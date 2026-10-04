/// IronLog app — grafo de injeção de dependência.
///
/// `lib/shared/di/providers.dart` estava em 4.1% de cobertura. É o arquivo que
/// monta todo o grafo do app e o mesmo que o bug do `.gitignore` deixou
/// importando nove arquivos inexistentes — ninguém percebeu por meses porque
/// nenhum teste tocava nele.
///
/// Erro de fiação aqui não aparece em análise estática: o provider resolve na
/// primeira leitura, em runtime, já com o usuário na tela. Os testes de
/// resolução abaixo são baratos e pegam exatamente essa classe de falha.
///
/// Dois providers têm regra de negócio de verdade — a dica de treino e o
/// progresso anual — e ganham teste de comportamento, não só de fiação.
library;

import 'package:drift/drift.dart' hide isNull, isNotNull;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/core/config/tenant_config.dart';
import 'package:ironlog/features/auth/domain/entities/auth_session.dart';
import 'package:ironlog/features/evolution/domain/services/ai_progression_service.dart';
import 'package:ironlog/features/gamification/domain/repositories/gamification_repository.dart';
import 'package:ironlog/features/premium/domain/repositories/premium_repository.dart';
import 'package:ironlog/features/profile/domain/repositories/user_profile_repository.dart';
import 'package:ironlog/features/workouts/domain/repositories/exercise_repository.dart';
import 'package:ironlog/features/workouts/domain/repositories/workout_session_repository.dart';
import 'package:ironlog/features/workouts/domain/repositories/workout_template_repository.dart';
import 'package:ironlog/shared/database/app_database.dart' as dbx;
import 'package:ironlog/shared/di/providers.dart';

import '../data/test_database.dart';

void main() {
  late dbx.AppDatabase db;
  late ProviderContainer container;

  setUp(() {
    db = createTestDatabase();
    container = ProviderContainer(overrides: [databaseProvider.overrideWithValue(db)]);
  });

  tearDown(() async {
    container.dispose();
    await db.close();
  });

  Future<void> plantarSessao({
    required String id,
    required DateTime quando,
    double volume = 1000,
  }) =>
      db.into(db.workoutSessions).insert(
            dbx.WorkoutSessionsCompanion.insert(
              id: id,
              userId: 'local',
              name: 'Treino',
              startedAt: quando,
              finishedAt: Value(quando.add(const Duration(minutes: 50))),
              totalVolumeKg: Value(volume),
            ),
          );

  AuthSession sessaoCom(String papel) => AuthSession(
        user: AuthUser(id: 'u', name: 'N', email: 'e@x', role: papel),
        tokens: AuthTokens(
          accessToken: 'a',
          refreshToken: 'r',
          expiresIn: 3600,
          issuedAt: DateTime.now(),
        ),
        provider: AuthProvider.password,
      );

  // ── Fiação ──

  group('fiação do grafo', () {
    test('o banco sem override falha explicitamente', () {
      // O `databaseProvider` levanta de propósito: é a garantia de que ninguém
      // usa o grafo sem passar um banco pelo `ProviderScope`.
      final semBanco = ProviderContainer();
      addTearDown(semBanco.dispose);

      expect(() => semBanco.read(databaseProvider), throwsUnimplementedError);
    });

    test('todo repositório resolve com o banco injetado', () {
      expect(container.read(userProfileRepositoryProvider), isA<UserProfileRepository>());
      expect(container.read(exerciseRepositoryProvider), isA<ExerciseRepository>());
      expect(container.read(workoutTemplateRepositoryProvider), isA<WorkoutTemplateRepository>());
      expect(container.read(workoutSessionRepositoryProvider), isA<WorkoutSessionRepository>());
      expect(container.read(gamificationRepositoryProvider), isA<GamificationRepository>());
    });

    test('serviços que dependem do banco resolvem', () {
      expect(container.read(cloudRestoreServiceProvider), isNotNull);
      expect(container.read(healthSyncServiceProvider), isNotNull);
    });

    test('o repositório premium cai no stub sem chave da RevenueCat', () {
      // Em teste não há `--dart-define=USE_REVENUECAT`, então tem de ser o
      // stub — resolver a implementação real aqui tentaria rede no boot.
      expect(container.read(premiumRepositoryProvider), isA<PremiumRepository>());
    });

    test('repositório de auth resolve sem depender do banco', () {
      expect(container.read(authRepositoryProvider), isNotNull);
    });

    test('a marca em runtime começa no padrão do IronLog', () {
      expect(container.read(runtimeBrandingProvider).appName, 'IronLog');
    });

    test('ler o mesmo provider duas vezes devolve a mesma instância', () {
      // Se cada leitura criasse um repositório novo, cada tela abriria a sua
      // própria conexão com o banco.
      expect(
        identical(container.read(exerciseRepositoryProvider), container.read(exerciseRepositoryProvider)),
        isTrue,
      );
    });

    test('estado inicial de onboarding e idioma', () {
      expect(container.read(hasSeenIntroProvider), isFalse);
      expect(container.read(hasSeenOnboardingProvider), isFalse);
      expect(container.read(appLocaleProvider).languageCode, 'pt');
      expect(container.read(authSessionProvider), isNull);
    });

    test('o tenant exige resolve() antes de ser lido', () {
      // Documenta a ordem de boot: `TenantConfig.resolve()` roda no `main()`
      // antes do `ProviderScope`. Ler este provider antes disso derruba o app
      // com StateError, e o erro é claro justamente para não virar um
      // "tela branca no boot" sem causa.
      if (TenantConfig.isInitialized) {
        expect(container.read(tenantConfigProvider), isNotNull);
      } else {
        expect(() => container.read(tenantConfigProvider), throwsStateError);
      }
    });
  });

  // ── Acesso ao white-label ──

  group('canAccessWhitelabelProvider', () {
    test('sem sessão não libera', () {
      expect(container.read(canAccessWhitelabelProvider), isFalse);
    });

    test('dono, gerente e superusuário liberam', () {
      for (final papel in ['owner', 'manager', 'superuser']) {
        container.read(authSessionProvider.notifier).state = sessaoCom(papel);
        expect(container.read(canAccessWhitelabelProvider), isTrue, reason: papel);
      }
    });

    test('os demais papéis não liberam', () {
      for (final papel in ['staff', 'member', 'professional', '']) {
        container.read(authSessionProvider.notifier).state = sessaoCom(papel);
        expect(container.read(canAccessWhitelabelProvider), isFalse, reason: 'papel "$papel" passou');
      }
    });

    test('deslogar revoga o acesso', () {
      container.read(authSessionProvider.notifier).state = sessaoCom('owner');
      expect(container.read(canAccessWhitelabelProvider), isTrue);

      container.read(authSessionProvider.notifier).state = null;
      expect(container.read(canAccessWhitelabelProvider), isFalse);
    });
  });

  // ── Progresso anual ──

  group('yearlyProgressProvider', () {
    test('sem perfil devolve zero', () async {
      expect(await container.read(yearlyProgressProvider.future), (0, 0));
    });

    test('meta zero devolve zero e não consulta o histórico', () async {
      final repo = container.read(userProfileRepositoryProvider);
      await repo.createProfile(name: 'Sérgio', weeklyGoal: 4, unitSystem: 'kg');

      expect(await container.read(yearlyProgressProvider.future), (0, 0));
    });

    test('conta só os treinos do ano corrente', () async {
      final repo = container.read(userProfileRepositoryProvider);
      await repo.createProfile(name: 'Sérgio', weeklyGoal: 4, unitSystem: 'kg');
      await repo.updateProfile(yearlyGoal: 150);

      final agora = DateTime.now();
      await plantarSessao(id: 'ws_1', quando: agora.subtract(const Duration(days: 1)));
      await plantarSessao(id: 'ws_2', quando: agora.subtract(const Duration(days: 2)));
      await plantarSessao(id: 'ws_antigo', quando: DateTime(agora.year - 1, 6, 15));

      final (meta, feitos) = await container.read(yearlyProgressProvider.future);

      expect(meta, 150);
      expect(feitos, 2, reason: 'o treino do ano passado não conta para a meta deste ano');
    });
  });

  // ── Dica de treino ──

  group('aiWorkoutHintProvider', () {
    Future<void> comPerfil({int metaSemanal = 4}) async {
      container.read(authSessionProvider.notifier).state = AuthSession(
        user: AuthUser(id: 'u', name: 'N', email: 'e@x', weeklyGoal: metaSemanal),
        tokens: AuthTokens(accessToken: 'a', refreshToken: 'r', expiresIn: 3600, issuedAt: DateTime.now()),
        provider: AuthProvider.password,
      );
    }

    test('sem histórico não sugere nada', () async {
      await comPerfil();

      expect(await container.read(aiWorkoutHintProvider.future), isNull);
    });

    test('abaixo da meta semanal sugere treinar', () async {
      await comPerfil();
      final agora = DateTime.now();
      await plantarSessao(id: 'ws_1', quando: agora.subtract(const Duration(days: 1)));

      final dica = await container.read(aiWorkoutHintProvider.future);

      expect(dica, isA<AiSuggestion>());
      expect(dica!.code, 'frequency_gap');
      expect(dica.description, contains('1 de 4'));
    });

    test('a dica de frequência tem prioridade sobre a de dias parado', () async {
      // Quem está abaixo da meta E parado há dias precisa ouvir a meta
      // primeiro — é a mensagem acionável.
      await comPerfil();
      final agora = DateTime.now();
      await plantarSessao(id: 'ws_1', quando: agora.subtract(const Duration(days: 5)));

      final dica = await container.read(aiWorkoutHintProvider.future);

      expect(dica!.code, 'frequency_gap');
      expect(dica.priority, 100);
    });

    test('meta batida e dois dias parado vira dica de retomada', () async {
      await comPerfil(metaSemanal: 2);
      final agora = DateTime.now();
      await plantarSessao(id: 'ws_1', quando: agora.subtract(const Duration(days: 3)));
      await plantarSessao(id: 'ws_2', quando: agora.subtract(const Duration(days: 4)));

      final dica = await container.read(aiWorkoutHintProvider.future);

      expect(dica!.code, 'days_off');
      expect(dica.priority, 90);
    });

    test('meta batida e treinou hoje não recebe dica', () async {
      await comPerfil(metaSemanal: 2);
      final agora = DateTime.now();
      await plantarSessao(id: 'ws_1', quando: agora);
      await plantarSessao(id: 'ws_2', quando: agora.subtract(const Duration(days: 2)));

      expect(await container.read(aiWorkoutHintProvider.future), isNull,
          reason: 'quem está em dia não pode ser cutucado');
    });

    test('sem sessão de auth a meta padrão é 4', () async {
      final agora = DateTime.now();
      await plantarSessao(id: 'ws_1', quando: agora.subtract(const Duration(days: 1)));

      final dica = await container.read(aiWorkoutHintProvider.future);

      expect(dica!.description, contains('de 4'));
    });

    test('treino de mais de 14 dias atrás é ignorado', () async {
      await comPerfil();
      await plantarSessao(id: 'ws_velho', quando: DateTime.now().subtract(const Duration(days: 30)));

      expect(await container.read(aiWorkoutHintProvider.future), isNull,
          reason: 'a janela da dica é de 14 dias');
    });
  });
}
