import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/core/utils/local_storage.dart';
import 'package:ironlog/features/auth/data/session_storage.dart';
import 'package:ironlog/features/auth/domain/entities/auth_session.dart';
import 'package:ironlog/features/profile/data/repositories/user_profile_repository_impl.dart';
import 'package:ironlog/shared/database/app_database.dart' as dbx;
import 'package:shared_preferences/shared_preferences.dart';

import 'test_database.dart';

void main() {
  group('UserProfileRepositoryImpl', () {
    late dbx.AppDatabase db;
    late UserProfileRepositoryImpl repo;

    setUp(() {
      db = createTestDatabase();
      repo = UserProfileRepositoryImpl(db);
    });

    tearDown(() => db.close());

    test('instalação nova não tem perfil', () async {
      expect(await repo.hasProfile(), isFalse);
      expect(await repo.getProfile(), isNull);
    });

    test('criar e ler de volta', () async {
      final created = await repo.createProfile(
        name: '  Sérgio  ',
        weeklyGoal: 5,
        unitSystem: 'kg',
        bodyWeightKg: 82.5,
      );

      final profile = created.getOrElse(() => throw StateError('esperava Right'));
      expect(profile.name, 'Sérgio', reason: 'espaços nas pontas são removidos');
      expect(profile.weeklyGoal, 5);
      expect(profile.bodyWeightKg, 82.5);
      expect(await repo.hasProfile(), isTrue);
    });

    test('refazer o onboarding não cria um segundo perfil', () async {
      await repo.createProfile(name: 'Primeiro', weeklyGoal: 3, unitSystem: 'kg');
      final second = await repo.createProfile(name: 'Segundo', weeklyGoal: 4, unitSystem: 'kg');

      expect(second.isRight(), isTrue);
      final rows = await db.select(db.userProfile).get();
      expect(rows.length, 1);
      expect(rows.single.name, 'Segundo');
    });

    test('meta semanal fora de 1..7 é recusada', () async {
      expect((await repo.createProfile(name: 'X', weeklyGoal: 0, unitSystem: 'kg')).isLeft(), isTrue);
      expect((await repo.createProfile(name: 'X', weeklyGoal: 8, unitSystem: 'kg')).isLeft(), isTrue);
    });

    test('nome em branco é recusado', () async {
      expect((await repo.createProfile(name: '   ', weeklyGoal: 3, unitSystem: 'kg')).isLeft(),
          isTrue);
    });

    test('atualização parcial preserva os campos não informados', () async {
      await repo.createProfile(
        name: 'Sérgio',
        weeklyGoal: 5,
        unitSystem: 'kg',
        bodyWeightKg: 82.5,
      );

      final updated = await repo.updateProfile(weeklyGoal: 6);
      final profile = updated.getOrElse(() => throw StateError('esperava Right'));

      expect(profile.weeklyGoal, 6);
      expect(profile.name, 'Sérgio', reason: 'não informado, não muda');
      expect(profile.bodyWeightKg, 82.5);
    });

    test('atualizar sem perfil devolve NotFound', () async {
      expect((await repo.updateProfile(name: 'X')).isLeft(), isTrue);
    });

    test('flags de disclaimer e onboarding são gravadas', () async {
      await repo.createProfile(name: 'Sérgio', weeklyGoal: 4, unitSystem: 'kg');

      expect((await repo.acceptDisclaimer()).isRight(), isTrue);
      expect((await repo.completeOnboarding()).isRight(), isTrue);

      final profile = await repo.getProfile();
      expect(profile!.hasAcceptedDisclaimer, isTrue);
      expect(profile.hasSeenOnboarding, isTrue);
    });
  });

  group('AuthSessionStorage', () {
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      await LocalStorage.init();
    });

    AuthSession sessionOf({String id = 'usr_1', bool premium = false}) => AuthSession(
          user: AuthUser(
            id: id,
            name: 'Sérgio',
            email: 'sergio@example.com',
            avatarUrl: 'https://cdn.example.com/a.png',
            isPremium: premium,
            role: 'owner',
          ),
          tokens: AuthTokens(
            accessToken: 'access-123',
            refreshToken: 'refresh-456',
            expiresIn: 3600,
            issuedAt: DateTime(2026, 8, 10, 12),
          ),
          provider: AuthProvider.google,
        );

    test('sem nada gravado, restore devolve null', () {
      expect(AuthSessionStorage.restore(), isNull);
    });

    test('persist e restore preservam usuário, tokens e provedor', () async {
      await AuthSessionStorage.persist(sessionOf(premium: true));

      final restored = AuthSessionStorage.restore();
      expect(restored, isNotNull);
      expect(restored!.user.id, 'usr_1');
      expect(restored.user.email, 'sergio@example.com');
      expect(restored.user.isPremium, isTrue);
      expect(restored.user.role, 'owner');
      expect(restored.tokens.accessToken, 'access-123');
      expect(restored.tokens.refreshToken, 'refresh-456');
      expect(restored.tokens.issuedAt, DateTime(2026, 8, 10, 12));
      expect(restored.provider, AuthProvider.google);
    });

    test('o token de sync acompanha o access token', () async {
      await AuthSessionStorage.persist(sessionOf());
      expect(LocalStorage.getString(StorageKeys.cloudSyncAuthToken), 'access-123');
    });

    test('gravação pela metade é tratada como ausência', () async {
      await AuthSessionStorage.persist(sessionOf());
      await LocalStorage.remove(StorageKeys.authAccessToken);

      expect(AuthSessionStorage.restore(), isNull,
          reason: 'meia sessão quebraria o app longe da causa');
    });

    test('clear apaga tudo, inclusive o token de sync', () async {
      await AuthSessionStorage.persist(sessionOf());
      await AuthSessionStorage.clear();

      expect(AuthSessionStorage.restore(), isNull);
      expect(LocalStorage.getString(StorageKeys.cloudSyncAuthToken), isNull);
      expect(LocalStorage.getString(StorageKeys.authUserEmail), isNull);
    });

    test('avatar ausente não deixa lixo da sessão anterior', () async {
      await AuthSessionStorage.persist(sessionOf());
      expect(LocalStorage.getString(StorageKeys.authUserAvatarUrl), isNotNull);

      final semAvatar = AuthSession(
        user: const AuthUser(id: 'usr_2', name: 'Outro', email: 'o@example.com'),
        tokens: AuthTokens(
          accessToken: 'a',
          refreshToken: 'r',
          expiresIn: 60,
          issuedAt: DateTime(2026, 8, 11),
        ),
        provider: AuthProvider.password,
      );
      await AuthSessionStorage.persist(semAvatar);

      expect(LocalStorage.getString(StorageKeys.authUserAvatarUrl), isNull);
    });
  });
}
