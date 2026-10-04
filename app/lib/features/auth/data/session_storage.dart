import '../../../core/utils/local_storage.dart';
import '../domain/entities/auth_session.dart';

/// Persistência local da sessão autenticada.
///
/// As chaves já existiam em [StorageKeys]; esta classe é a única que as lê e
/// escreve, para que o formato do que fica em disco viva num lugar só.
///
/// [restore] é síncrono de propósito: `main()` precisa da sessão antes de
/// montar a árvore de widgets, e o [LocalStorage] já foi inicializado nesse
/// ponto. Escrita e limpeza são assíncronas porque tocam o disco.
class AuthSessionStorage {
  const AuthSessionStorage._();

  /// Grava a sessão inteira — usuário, tokens e provedor.
  static Future<void> persist(AuthSession session) async {
    final user = session.user;
    final tokens = session.tokens;

    await Future.wait([
      LocalStorage.setString(StorageKeys.authProvider, authProviderKey(session.provider)),
      LocalStorage.setString(StorageKeys.authAccessToken, tokens.accessToken),
      LocalStorage.setString(StorageKeys.authRefreshToken, tokens.refreshToken),
      LocalStorage.setInt(StorageKeys.authExpiresInSeconds, tokens.expiresIn),
      LocalStorage.setInt(
        StorageKeys.authIssuedAtEpoch,
        tokens.issuedAt.millisecondsSinceEpoch,
      ),
      LocalStorage.setString(StorageKeys.authUserId, user.id),
      LocalStorage.setString(StorageKeys.authUserName, user.name),
      LocalStorage.setString(StorageKeys.authUserEmail, user.email),
      LocalStorage.setBool(StorageKeys.authUserIsPremium, user.isPremium),
      LocalStorage.setString(StorageKeys.authUserRole, user.role),
      // O token de sync é o mesmo access token; guardá-lo aqui evita que o
      // serviço de nuvem precise conhecer o formato da sessão.
      LocalStorage.setString(StorageKeys.cloudSyncAuthToken, tokens.accessToken),
    ]);

    final avatarUrl = user.avatarUrl;
    if (avatarUrl == null || avatarUrl.isEmpty) {
      await LocalStorage.remove(StorageKeys.authUserAvatarUrl);
    } else {
      await LocalStorage.setString(StorageKeys.authUserAvatarUrl, avatarUrl);
    }
  }

  /// Devolve a sessão gravada, ou `null` se não houver uma utilizável.
  ///
  /// Uma sessão sem id de usuário ou sem access token é tratada como ausente:
  /// é o estado que sobra de uma gravação interrompida, e devolvê-la pela
  /// metade quebraria o app mais adiante, longe da causa.
  static AuthSession? restore() {
    final userId = LocalStorage.getString(StorageKeys.authUserId);
    final accessToken = LocalStorage.getString(StorageKeys.authAccessToken);
    if (userId == null || userId.isEmpty || accessToken == null || accessToken.isEmpty) {
      return null;
    }

    final issuedAtEpoch = LocalStorage.getInt(StorageKeys.authIssuedAtEpoch);
    final tokens = AuthTokens(
      accessToken: accessToken,
      refreshToken: LocalStorage.getString(StorageKeys.authRefreshToken) ?? '',
      expiresIn: LocalStorage.getInt(StorageKeys.authExpiresInSeconds, defaultValue: 3600),
      issuedAt: issuedAtEpoch > 0
          ? DateTime.fromMillisecondsSinceEpoch(issuedAtEpoch)
          : DateTime.now(),
    );

    final user = AuthUser(
      id: userId,
      name: LocalStorage.getString(StorageKeys.authUserName) ?? '',
      email: LocalStorage.getString(StorageKeys.authUserEmail) ?? '',
      avatarUrl: LocalStorage.getString(StorageKeys.authUserAvatarUrl),
      isPremium: LocalStorage.getBool(StorageKeys.authUserIsPremium),
      role: LocalStorage.getString(StorageKeys.authUserRole) ?? 'member',
    );

    return AuthSession(
      user: user,
      tokens: tokens,
      provider: authProviderFromKey(
        LocalStorage.getString(StorageKeys.authProvider) ?? 'password',
      ),
    );
  }

  /// Apaga a sessão. Usado no logout.
  static Future<void> clear() async {
    await Future.wait([
      LocalStorage.remove(StorageKeys.authProvider),
      LocalStorage.remove(StorageKeys.authAccessToken),
      LocalStorage.remove(StorageKeys.authRefreshToken),
      LocalStorage.remove(StorageKeys.authExpiresInSeconds),
      LocalStorage.remove(StorageKeys.authIssuedAtEpoch),
      LocalStorage.remove(StorageKeys.authUserId),
      LocalStorage.remove(StorageKeys.authUserName),
      LocalStorage.remove(StorageKeys.authUserEmail),
      LocalStorage.remove(StorageKeys.authUserAvatarUrl),
      LocalStorage.remove(StorageKeys.authUserIsPremium),
      LocalStorage.remove(StorageKeys.authUserRole),
      LocalStorage.remove(StorageKeys.cloudSyncAuthToken),
    ]);
  }
}
