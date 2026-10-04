import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ironlog/core/errors/failures.dart';
import 'package:ironlog/features/auth/data/repositories/auth_repository_impl.dart';
import 'package:ironlog/features/auth/domain/entities/auth_session.dart';

/// Cobre o consumo do envelope da API (`{success, data, meta}` no sucesso,
/// `{success: false, error: {code, message}}` no erro).
///
/// Esse contrato esteve quebrado do lado do servidor até esta auditoria — todo
/// erro saía sem `error.code` —, então vale travar o formato dos dois lados.
void main() {
  const baseUrl = 'https://api.test';

  http.Response okSession() => http.Response(
        jsonEncode({
          'success': true,
          'data': {
            'user': {
              'id': 'usr_1',
              'name': 'Sérgio',
              'email': 'sergio@example.com',
              'weekly_goal': 5,
              'unit_system': 'kg',
              'is_premium': true,
              'yearly_goal': 100,
              'role': 'owner',
            },
            'tokens': {
              'access_token': 'access-123',
              'refresh_token': 'refresh-456',
              'expires_in': 7200,
            },
          },
          'meta': {'requestId': 'abc'},
        }),
        200,
        headers: const {'content-type': 'application/json'},
      );

  http.Response apiError(int status, String code, String message) => http.Response(
        jsonEncode({
          'success': false,
          'error': {'code': code, 'message': message},
        }),
        status,
        headers: const {'content-type': 'application/json'},
      );

  AuthRepositoryImpl repoWith(Future<http.Response> Function(http.Request) handler) =>
      AuthRepositoryImpl(baseUrl: baseUrl, client: MockClient(handler));

  group('login e registro', () {
    test('mapeia usuário e tokens do envelope', () async {
      final repo = repoWith((_) async => okSession());

      final result = await repo.loginWithEmail(email: 'a@b.com', password: 'x');
      final session = result.getOrElse(() => throw StateError('esperava Right'));

      expect(session.user.id, 'usr_1');
      expect(session.user.weeklyGoal, 5);
      expect(session.user.isPremium, isTrue);
      expect(session.user.role, 'owner');
      expect(session.tokens.accessToken, 'access-123');
      expect(session.tokens.expiresIn, 7200);
      expect(session.provider, AuthProvider.password);
    });

    test('monta a URL com /api/v1 quando a base não traz o prefixo', () async {
      late Uri seen;
      final repo = repoWith((request) async {
        seen = request.url;
        return okSession();
      });

      await repo.loginWithEmail(email: 'a@b.com', password: 'x');
      expect(seen.toString(), 'https://api.test/api/v1/auth/login');
    });

    test('não duplica o prefixo quando a base já termina em /api/v1', () async {
      late Uri seen;
      final repo = AuthRepositoryImpl(
        baseUrl: 'https://api.test/api/v1',
        client: MockClient((request) async {
          seen = request.url;
          return okSession();
        }),
      );

      await repo.loginWithEmail(email: 'a@b.com', password: 'x');
      expect(seen.toString(), 'https://api.test/api/v1/auth/login');
    });

    test('e-mail e nome vão sem espaço nas pontas', () async {
      late Map<String, dynamic> body;
      final repo = repoWith((request) async {
        body = jsonDecode(request.body) as Map<String, dynamic>;
        return okSession();
      });

      await repo.registerWithEmail(name: '  Sérgio ', email: ' a@b.com ', password: 'x');
      expect(body['name'], 'Sérgio');
      expect(body['email'], 'a@b.com');
    });

    test('401 vira falha de validação com a mensagem da API', () async {
      final repo = repoWith(
        (_) async => apiError(401, 'INVALID_CREDENTIALS', 'E-mail ou senha incorretos.'),
      );

      final result = await repo.loginWithEmail(email: 'a@b.com', password: 'errada');
      final failure = result.swap().getOrElse(() => throw StateError('esperava Left'));

      expect(failure, isA<ValidationFailure>());
      expect(failure.message, 'E-mail ou senha incorretos.');
    });

    test('500 vira falha de servidor', () async {
      final repo = repoWith((_) async => apiError(500, 'INTERNAL_ERROR', 'Deu ruim.'));

      final result = await repo.loginWithEmail(email: 'a@b.com', password: 'x');
      final failure = result.swap().getOrElse(() => throw StateError('esperava Left'));

      expect(failure, isA<ServerFailure>());
    });

    test('erro sem corpo JSON ainda produz mensagem utilizável', () async {
      final repo = repoWith((_) async => http.Response('<html>502</html>', 502));

      final result = await repo.loginWithEmail(email: 'a@b.com', password: 'x');
      final failure = result.swap().getOrElse(() => throw StateError('esperava Left'));

      expect(failure, isA<ServerFailure>());
      expect(failure.message, contains('502'));
    });

    test('falha de rede é distinta de erro do servidor', () async {
      final repo = repoWith((_) async => throw http.ClientException('sem rota'));

      final result = await repo.loginWithEmail(email: 'a@b.com', password: 'x');
      final failure = result.swap().getOrElse(() => throw StateError('esperava Left'));

      expect(failure, isA<NetworkFailure>(),
          reason: 'app offline-first precisa separar "sem rede" de "senha errada"');
    });

    test('resposta 200 sem tokens é recusada', () async {
      final repo = repoWith(
        (_) async => http.Response(
          jsonEncode({'success': true, 'data': {'user': {'id': 'x', 'name': 'n', 'email': 'e'}}}),
          200,
        ),
      );

      final result = await repo.loginWithEmail(email: 'a@b.com', password: 'x');
      expect(result.isLeft(), isTrue);
    });

    test('sem URL base configurada devolve falha explícita', () async {
      const repo = AuthRepositoryImpl(baseUrl: '');

      final result = await repo.loginWithEmail(email: 'a@b.com', password: 'x');
      final failure = result.swap().getOrElse(() => throw StateError('esperava Left'));

      expect(failure, isA<ValidationFailure>());
      expect(failure.message, contains('API_BASE_URL'));
    });
  });

  group('login social', () {
    test('envia o provedor e preserva-o na sessão', () async {
      late Map<String, dynamic> body;
      final repo = repoWith((request) async {
        body = jsonDecode(request.body) as Map<String, dynamic>;
        return okSession();
      });

      final result = await repo.loginWithSocial(
        provider: AuthProvider.google,
        providerUserId: 'g-1',
        idToken: 'tok',
      );

      expect(body['provider'], 'google');
      expect(body['provider_user_id'], 'g-1');
      expect(body['id_token'], 'tok');
      expect(
        result.getOrElse(() => throw StateError('esperava Right')).provider,
        AuthProvider.google,
      );
    });

    test('campos opcionais ausentes não vão no corpo', () async {
      late Map<String, dynamic> body;
      final repo = repoWith((request) async {
        body = jsonDecode(request.body) as Map<String, dynamic>;
        return okSession();
      });

      await repo.loginWithSocial(provider: AuthProvider.apple, providerUserId: 'a-1');

      expect(body.containsKey('avatar_url'), isFalse);
      expect(body.containsKey('id_token'), isFalse);
    });
  });

  group('refresh', () {
    test('aceita tokens na raiz do payload', () async {
      final repo = repoWith(
        (_) async => http.Response(
          jsonEncode({
            'success': true,
            'data': {'access_token': 'novo', 'refresh_token': 'r2', 'expires_in': 60},
          }),
          200,
        ),
      );

      final result = await repo.refreshSession(refreshToken: 'antigo');
      final tokens = result.getOrElse(() => throw StateError('esperava Right'));

      expect(tokens.accessToken, 'novo');
      expect(tokens.expiresIn, 60);
    });

    test('aceita tokens aninhados', () async {
      final repo = repoWith(
        (_) async => http.Response(
          jsonEncode({
            'success': true,
            'data': {
              'tokens': {'access_token': 'novo', 'refresh_token': 'r2', 'expires_in': 60},
            },
          }),
          200,
        ),
      );

      final result = await repo.refreshSession(refreshToken: 'antigo');
      expect(result.getOrElse(() => throw StateError('esperava Right')).accessToken, 'novo');
    });

    test('refresh recusado devolve falha', () async {
      final repo = repoWith((_) async => apiError(401, 'TOKEN_EXPIRED', 'Sessão expirada.'));

      final result = await repo.refreshSession(refreshToken: 'vencido');
      expect(result.isLeft(), isTrue);
    });
  });
}
