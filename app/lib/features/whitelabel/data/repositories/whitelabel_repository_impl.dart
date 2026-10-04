import 'dart:convert';

import 'package:dartz/dartz.dart';
import 'package:http/http.dart' as http;

import '../../../../core/config/app_env.dart';
import '../../../../core/errors/failures.dart';
import '../../domain/entities/gym_branding.dart';
import '../../domain/repositories/whitelabel_repository.dart';

/// Configuração white-label contra a API do IronLog.
class WhitelabelRepositoryImpl implements WhitelabelRepository {
  const WhitelabelRepositoryImpl({
    http.Client? client,
    String? baseUrl,
    String? Function()? tokenProvider,
  })  : _client = client,
        _baseUrl = baseUrl,
        _tokenProvider = tokenProvider;

  final http.Client? _client;
  final String? _baseUrl;
  final String? Function()? _tokenProvider;

  http.Client get _http => _client ?? http.Client();

  static const _missingBaseUrl = ValidationFailure(
    'A URL da API não foi configurada nesta build (API_BASE_URL).',
  );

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

  Map<String, String> _headers() {
    final token = (_tokenProvider?.call() ?? AppEnv.apiAuthToken).trim();
    return {
      'Content-Type': 'application/json',
      if (token.isNotEmpty) 'Authorization': 'Bearer $token',
    };
  }

  static dynamic _payloadOf(dynamic body) {
    if (body is Map<String, dynamic> && body.containsKey('data')) return body['data'];
    return body;
  }

  static Failure _falhaDe(http.Response response, String acaoPadrao) {
    try {
      final body = jsonDecode(response.body);
      if (body is Map<String, dynamic>) {
        final erro = body['error'];
        if (erro is Map && erro['message'] is String) {
          return ServerFailure(erro['message'] as String);
        }
      }
    } catch (_) {
      // corpo não-JSON: cai na mensagem padrão
    }
    return ServerFailure('$acaoPadrao (HTTP ${response.statusCode}).');
  }

  @override
  Future<Either<Failure, GymBranding?>> getMyConfig() async {
    final uri = _uri('/whitelabel/config/me');
    if (uri == null) return const Left(_missingBaseUrl);

    try {
      final response = await _http.get(uri, headers: _headers());
      if (response.statusCode == 404) return const Right(null);
      if (response.statusCode != 200) {
        return Left(_falhaDe(response, 'Falha ao carregar configuração'));
      }

      final payload = _payloadOf(jsonDecode(response.body));
      // A API devolve `data: null` para quem ainda não configurou marca —
      // é o caminho normal de quem está começando, não erro.
      if (payload is! Map<String, dynamic>) return const Right(null);
      return Right(GymBranding.fromApi(payload));
    } catch (e) {
      return Left(NetworkFailure('Erro de conexão: $e'));
    }
  }

  @override
  Future<Either<Failure, GymBranding>> upsertMyConfig(Map<String, dynamic> payload) async {
    final uri = _uri('/whitelabel/config/me');
    if (uri == null) return const Left(_missingBaseUrl);

    try {
      final response = await _http.post(uri, headers: _headers(), body: jsonEncode(payload));
      if (response.statusCode != 200 && response.statusCode != 201) {
        return Left(_falhaDe(response, 'Erro ao salvar'));
      }

      final corpo = _payloadOf(jsonDecode(response.body));
      if (corpo is! Map<String, dynamic>) {
        return const Left(ServerFailure('Resposta inesperada ao salvar a marca.'));
      }
      return Right(GymBranding.fromApi(corpo));
    } catch (e) {
      return Left(NetworkFailure('Erro de conexão: $e'));
    }
  }
}
