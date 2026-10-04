import 'dart:convert';

import 'package:dartz/dartz.dart';
import 'package:http/http.dart' as http;

import '../../../../core/config/app_env.dart';
import '../../../../core/errors/failures.dart';
import '../../domain/entities/auth_session.dart';
import '../../domain/repositories/auth_repository.dart';

/// Autenticação contra a API do IronLog.
///
/// A API responde no envelope `{success, data, meta}` e, nos erros, em
/// `{success: false, error: {code, message}}`. As mensagens de erro exibidas
/// ao usuário vêm de `error.message` quando existe, porque o backend já
/// escreve em português e com o contexto certo.
class AuthRepositoryImpl implements AuthRepository {
  /// [baseUrl] e [client] existem para o teste poder apontar para um servidor
  /// falso: `AppEnv.apiBaseUrl` é `String.fromEnvironment`, resolvido em tempo
  /// de compilação, e sem essa costura o repositório só teria o caminho de
  /// "URL não configurada" exercitável.
  const AuthRepositoryImpl({http.Client? client, String? baseUrl})
      : _client = client,
        _baseUrl = baseUrl;

  final http.Client? _client;
  final String? _baseUrl;

  http.Client get _http => _client ?? http.Client();

  Uri? _uri(String path) {
    final baseUrl = (_baseUrl ?? AppEnv.apiBaseUrl).trim();
    if (baseUrl.isEmpty) return null;

    var normalized = baseUrl;
    if (normalized.endsWith('/')) {
      normalized = normalized.substring(0, normalized.length - 1);
    }
    return Uri.parse(
      normalized.endsWith('/api/v1') ? '$normalized$path' : '$normalized/api/v1$path',
    );
  }

  static const _missingBaseUrl = ValidationFailure(
    'A URL da API não foi configurada nesta build (API_BASE_URL).',
  );

  /// Extrai o payload útil do envelope, tolerando o formato sem envelope.
  static Map<String, dynamic>? _payloadOf(dynamic body) {
    if (body is! Map<String, dynamic>) return null;
    final data = body['data'];
    if (data is Map<String, dynamic>) return data;
    return body;
  }

  static Failure _failureFrom(http.Response response) {
    try {
      final body = jsonDecode(response.body);
      if (body is Map<String, dynamic>) {
        final error = body['error'];
        if (error is Map<String, dynamic>) {
          final message = error['message'];
          if (message is String && message.isNotEmpty) {
            // 401/403 no login são credencial inválida, não falha de rede.
            return response.statusCode == 401 || response.statusCode == 403
                ? ValidationFailure(message)
                : ServerFailure(message);
          }
        }
      }
    } catch (_) {
      // Corpo não-JSON cai na mensagem genérica abaixo.
    }
    return ServerFailure('A API respondeu ${response.statusCode}.');
  }

  static AuthUser _userFrom(Map<String, dynamic> json) => AuthUser(
        id: (json['id'] ?? '').toString(),
        name: (json['name'] ?? '').toString(),
        email: (json['email'] ?? '').toString(),
        avatarUrl: json['avatar_url'] as String? ?? json['avatarUrl'] as String?,
        weeklyGoal: (json['weekly_goal'] ?? json['weeklyGoal'] ?? 4) as int,
        unitSystem: (json['unit_system'] ?? json['unitSystem'] ?? 'kg').toString(),
        isPremium: (json['is_premium'] ?? json['isPremium'] ?? false) as bool,
        yearlyGoal: (json['yearly_goal'] ?? json['yearlyGoal'] ?? 0) as int,
        bodyWeightKg: (json['body_weight_kg'] ?? json['bodyWeightKg']) as double?,
        role: (json['role'] ?? 'member').toString(),
      );

  static AuthTokens _tokensFrom(Map<String, dynamic> json) => AuthTokens(
        accessToken: (json['access_token'] ?? json['accessToken'] ?? '').toString(),
        refreshToken: (json['refresh_token'] ?? json['refreshToken'] ?? '').toString(),
        expiresIn: (json['expires_in'] ?? json['expiresIn'] ?? 3600) as int,
        issuedAt: DateTime.now(),
      );

  Future<Either<Failure, AuthSession>> _postSession(
    String path,
    Map<String, dynamic> body,
    AuthProvider provider,
  ) async {
    final uri = _uri(path);
    if (uri == null) return const Left(_missingBaseUrl);

    try {
      final response = await _http.post(
        uri,
        headers: const {'Content-Type': 'application/json'},
        body: jsonEncode(body),
      );

      if (response.statusCode < 200 || response.statusCode >= 300) {
        return Left(_failureFrom(response));
      }

      final payload = _payloadOf(jsonDecode(response.body));
      final user = payload?['user'];
      final tokens = payload?['tokens'];
      if (user is! Map<String, dynamic> || tokens is! Map<String, dynamic>) {
        return const Left(ServerFailure('A resposta da API veio sem usuário ou tokens.'));
      }

      return Right(AuthSession(
        user: _userFrom(user),
        tokens: _tokensFrom(tokens),
        provider: provider,
      ));
    } catch (e) {
      return Left(NetworkFailure('Não foi possível falar com o servidor: $e'));
    }
  }

  @override
  Future<Either<Failure, AuthSession>> registerWithEmail({
    required String name,
    required String email,
    required String password,
    String? deviceId,
  }) {
    return _postSession(
      '/auth/register',
      {
        'name': name.trim(),
        'email': email.trim(),
        'password': password,
        if (deviceId != null) 'device_id': deviceId,
      },
      AuthProvider.password,
    );
  }

  @override
  Future<Either<Failure, AuthSession>> loginWithEmail({
    required String email,
    required String password,
    String? deviceId,
  }) {
    return _postSession(
      '/auth/login',
      {
        'email': email.trim(),
        'password': password,
        if (deviceId != null) 'device_id': deviceId,
      },
      AuthProvider.password,
    );
  }

  @override
  Future<Either<Failure, AuthSession>> loginWithSocial({
    required AuthProvider provider,
    required String providerUserId,
    String? email,
    String? name,
    String? avatarUrl,
    String? idToken,
    String? deviceId,
  }) {
    return _postSession(
      '/auth/social-login',
      {
        'provider': authProviderKey(provider),
        'provider_user_id': providerUserId,
        if (email != null) 'email': email.trim(),
        if (name != null) 'name': name.trim(),
        if (avatarUrl != null) 'avatar_url': avatarUrl,
        if (idToken != null) 'id_token': idToken,
        if (deviceId != null) 'device_id': deviceId,
      },
      provider,
    );
  }

  @override
  Future<Either<Failure, AuthTokens>> refreshSession({
    required String refreshToken,
  }) async {
    final uri = _uri('/auth/refresh');
    if (uri == null) return const Left(_missingBaseUrl);

    try {
      final response = await _http.post(
        uri,
        headers: const {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh_token': refreshToken}),
      );

      if (response.statusCode < 200 || response.statusCode >= 300) {
        return Left(_failureFrom(response));
      }

      final payload = _payloadOf(jsonDecode(response.body));
      if (payload == null) {
        return const Left(ServerFailure('A resposta da API veio vazia.'));
      }
      // O refresh pode devolver os tokens na raiz do payload ou aninhados.
      final tokens = payload['tokens'];
      return Right(_tokensFrom(tokens is Map<String, dynamic> ? tokens : payload));
    } catch (e) {
      return Left(NetworkFailure('Não foi possível renovar a sessão: $e'));
    }
  }
}
