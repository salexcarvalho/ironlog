import 'dart:convert';

import 'package:dartz/dartz.dart';
import 'package:http/http.dart' as http;

import '../../../../core/config/app_env.dart';
import '../../../../core/errors/failures.dart';
import '../../domain/entities/professional.dart';
import '../../domain/repositories/marketplace_repository.dart';

/// Marketplace contra a API do IronLog.
///
/// Concentra as chamadas que estavam espalhadas dentro das telas, cada uma com
/// sua cópia de `_buildUri` e `_headers`. O `client` e a `baseUrl` são
/// injetáveis pelo mesmo motivo do `AuthRepositoryImpl`: `AppEnv.apiBaseUrl` é
/// `String.fromEnvironment`, resolvido em tempo de compilação, e sem a costura
/// só o caminho de "URL não configurada" seria exercitável.
class MarketplaceRepositoryImpl implements MarketplaceRepository {
  const MarketplaceRepositoryImpl({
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

  Uri? _uri(String path, [Map<String, String>? params]) {
    final baseUrl = (_baseUrl ?? AppEnv.apiBaseUrl).trim();
    if (baseUrl.isEmpty) return null;

    var normalized = baseUrl;
    if (normalized.endsWith('/')) {
      normalized = normalized.substring(0, normalized.length - 1);
    }
    final full = normalized.endsWith('/api/v1') ? '$normalized$path' : '$normalized/api/v1$path';
    return Uri.parse(full).replace(queryParameters: params);
  }

  Map<String, String> _headers() {
    final token = (_tokenProvider?.call() ?? AppEnv.apiAuthToken).trim();
    return {
      'Content-Type': 'application/json',
      if (token.isNotEmpty) 'Authorization': 'Bearer $token',
    };
  }

  /// Extrai o payload do envelope `{success, data}`, tolerando o formato cru.
  static dynamic _payloadOf(dynamic body) {
    if (body is Map<String, dynamic> && body.containsKey('data')) return body['data'];
    return body;
  }

  /// Mensagem de erro do backend quando existe — ele já escreve em português
  /// e com o contexto certo.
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
  Future<Either<Failure, List<Professional>>> listProfessionals({
    String? query,
    String? specialty,
    int limit = 50,
  }) async {
    final params = <String, String>{'limit': '$limit'};
    final busca = query?.trim() ?? '';
    if (busca.isNotEmpty) params['q'] = busca;
    if (specialty != null && specialty.isNotEmpty && specialty != 'all') {
      params['specialty'] = specialty;
    }

    final uri = _uri('/marketplace/professionals', params);
    if (uri == null) return const Left(_missingBaseUrl);

    try {
      final response = await _http.get(uri, headers: _headers());
      if (response.statusCode != 200) {
        return Left(_falhaDe(response, 'Erro ao carregar profissionais'));
      }

      final payload = _payloadOf(jsonDecode(response.body));
      final lista = payload is List
          ? payload
          : payload is Map<String, dynamic>
              ? (payload['items'] as List? ?? const [])
              : const [];

      return Right(
        lista.whereType<Map>().map((e) => Professional.fromApi(e.cast<String, dynamic>())).toList(),
      );
    } catch (e) {
      return Left(NetworkFailure('Falha de conexão: $e'));
    }
  }

  @override
  Future<Either<Failure, Professional?>> getMyProfile() async {
    final uri = _uri('/marketplace/professionals/me');
    if (uri == null) return const Left(_missingBaseUrl);

    try {
      final response = await _http.get(uri, headers: _headers());
      // 404 é resposta legítima: o usuário ainda não criou perfil.
      if (response.statusCode == 404) return const Right(null);
      if (response.statusCode != 200) {
        return Left(_falhaDe(response, 'Erro ao carregar seu perfil'));
      }

      final payload = _payloadOf(jsonDecode(response.body));
      if (payload is! Map<String, dynamic>) return const Right(null);
      return Right(Professional.fromApi(payload));
    } catch (e) {
      return Left(NetworkFailure('Falha de conexão: $e'));
    }
  }

  @override
  Future<Either<Failure, Professional>> upsertMyProfile(Map<String, dynamic> payload) async {
    final uri = _uri('/marketplace/professionals/me');
    if (uri == null) return const Left(_missingBaseUrl);

    try {
      final response = await _http.post(uri, headers: _headers(), body: jsonEncode(payload));
      if (response.statusCode != 200 && response.statusCode != 201) {
        return Left(_falhaDe(response, 'Erro ao salvar seu perfil'));
      }

      final corpo = _payloadOf(jsonDecode(response.body));
      if (corpo is! Map<String, dynamic>) {
        return const Left(ServerFailure('Resposta inesperada ao salvar o perfil.'));
      }
      return Right(Professional.fromApi(corpo));
    } catch (e) {
      return Left(NetworkFailure('Falha de conexão: $e'));
    }
  }

  @override
  Future<Either<Failure, ReviewPage>> listReviews(
    String professionalId, {
    int page = 1,
    int pageSize = 20,
  }) async {
    final uri = _uri(
      '/marketplace/professionals/$professionalId/reviews',
      {'page': '$page', 'page_size': '$pageSize'},
    );
    if (uri == null) return const Left(_missingBaseUrl);

    try {
      final response = await _http.get(uri, headers: _headers());
      if (response.statusCode == 404) {
        return const Left(NotFoundFailure('Profissional não encontrado.'));
      }
      if (response.statusCode != 200) {
        return Left(_falhaDe(response, 'Erro ao carregar avaliações'));
      }

      final payload = _payloadOf(jsonDecode(response.body));
      if (payload is! Map<String, dynamic>) {
        return const Right(ReviewPage(items: [], total: 0, ratingAvg: 0, ratingCount: 0));
      }
      return Right(ReviewPage.fromApi(payload));
    } catch (e) {
      return Left(NetworkFailure('Falha de conexão: $e'));
    }
  }

  @override
  Future<Either<Failure, ProfessionalReview>> submitReview(
    String professionalId, {
    required int rating,
    String? comment,
  }) async {
    if (rating < 1 || rating > 5) {
      return const Left(ValidationFailure('A nota precisa estar entre 1 e 5.'));
    }

    final uri = _uri('/marketplace/professionals/$professionalId/reviews');
    if (uri == null) return const Left(_missingBaseUrl);

    try {
      final response = await _http.post(
        uri,
        headers: _headers(),
        body: jsonEncode({'rating': rating, 'comment': comment}),
      );
      if (response.statusCode == 403) {
        // O backend só aceita avaliação de quem teve consultoria; a mensagem
        // precisa dizer isso, não "erro 403".
        return const Left(
          ValidationFailure('Só é possível avaliar um profissional com quem você teve consultoria.'),
        );
      }
      if (response.statusCode != 200 && response.statusCode != 201) {
        return Left(_falhaDe(response, 'Erro ao enviar avaliação'));
      }

      final payload = _payloadOf(jsonDecode(response.body));
      if (payload is! Map<String, dynamic>) {
        return const Left(ServerFailure('Resposta inesperada ao enviar a avaliação.'));
      }
      return Right(ProfessionalReview.fromApi(payload));
    } catch (e) {
      return Left(NetworkFailure('Falha de conexão: $e'));
    }
  }
}
