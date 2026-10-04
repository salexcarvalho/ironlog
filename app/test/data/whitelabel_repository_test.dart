/// IronLog app — repositório da configuração white-label.
///
/// `whitelabel` era, junto com `marketplace`, uma das duas features sem
/// `domain/` e `data/`: a tela chamava `http.get`/`http.post` de dentro do
/// `State`, com sua própria cópia de `_buildUri` e `_headers`.
///
/// `APP_PLAN.md` §5.1 define Presentation → Domain → Data → Infrastructure.
library;

import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ironlog/core/errors/failures.dart';
import 'package:ironlog/features/whitelabel/data/repositories/whitelabel_repository_impl.dart';
import 'package:ironlog/features/whitelabel/domain/entities/gym_branding.dart';

void main() {
  late List<http.Request> requisicoes;

  setUp(() => requisicoes = []);

  WhitelabelRepositoryImpl repo(
    Future<http.Response> Function(http.Request) responder, {
    String? baseUrl = 'https://api.exemplo',
  }) =>
      WhitelabelRepositoryImpl(
        baseUrl: baseUrl,
        tokenProvider: () => 'token-123',
        client: MockClient((request) async {
          requisicoes.add(request);
          return responder(request);
        }),
      );

  http.Response ok(Object? corpo) => http.Response(jsonEncode({'success': true, 'data': corpo}), 200);

  Map<String, dynamic> marcaApi() => {
        'gym_name': 'Academia Titan',
        'gym_slug': 'academia-titan',
        'app_name': 'Titan Fitness',
        'primary_color_hex': '#0c6c76',
        'secondary_color_hex': '#1A2B3C',
        'logo_url': 'https://cdn/logo.png',
        'support_url': 'https://titan.example/suporte',
        'onboarding_message': 'Bem-vindo',
        'is_active': true,
      };

  // ── Leitura ──

  group('getMyConfig', () {
    test('converte a marca configurada', () async {
      final resultado = await repo((_) async => ok(marcaApi())).getMyConfig();

      final marca = resultado.getOrElse(() => throw StateError('esperava Right'))!;
      expect(marca.gymName, 'Academia Titan');
      expect(marca.appName, 'Titan Fitness');
      expect(marca.isActive, isTrue);
    });

    test('normaliza a cor para maiúsculas', () async {
      final resultado = await repo((_) async => ok(marcaApi())).getMyConfig();

      expect(resultado.getOrElse(() => throw StateError('x'))!.primaryColorHex, '#0C6C76');
    });

    test('cor malformada cai no padrão em vez de virar preto', () async {
      // A tela pinta a prévia com este valor; um formato diferente viraria
      // uma cor preta silenciosa.
      final resultado = await repo(
        (_) async => ok({...marcaApi(), 'primary_color_hex': 'laranja'}),
      ).getMyConfig();

      expect(resultado.getOrElse(() => throw StateError('x'))!.primaryColorHex, GymBranding.defaultPrimary);
    });

    test('data nula significa "ainda não configurou", não erro', () async {
      // É o caminho de quem está começando: o formulário abre com os padrões.
      final resultado = await repo((_) async => ok(null)).getMyConfig();

      expect(resultado.getOrElse(() => throw StateError('x')), isNull);
    });

    test('404 também significa "ainda não configurou"', () async {
      final resultado = await repo((_) async => http.Response('', 404)).getMyConfig();

      expect(resultado.getOrElse(() => throw StateError('x')), isNull);
    });

    test('manda o token', () async {
      await repo((_) async => ok(marcaApi())).getMyConfig();

      expect(requisicoes.single.headers['Authorization'], 'Bearer token-123');
    });

    test('erro do servidor preserva a mensagem dele', () async {
      final resultado = await repo(
        (_) async => http.Response(
          jsonEncode({'error': {'code': 'X', 'message': 'Sem permissão para esta academia'}}),
          403,
        ),
      ).getMyConfig();

      resultado.fold((f) => expect(f.message, 'Sem permissão para esta academia'), (_) => fail('deveria falhar'));
    });

    test('queda de rede vira NetworkFailure', () async {
      final resultado = await repo((_) async => throw Exception('sem rede')).getMyConfig();

      resultado.fold((f) => expect(f, isA<NetworkFailure>()), (_) => fail('deveria falhar'));
    });

    test('sem baseUrl falha antes de tentar a rede', () async {
      final resultado = await repo((_) async => ok(null), baseUrl: '').getMyConfig();

      expect(requisicoes, isEmpty);
      resultado.fold((f) => expect(f, isA<ValidationFailure>()), (_) => fail('deveria falhar'));
    });
  });

  // ── Escrita ──

  group('upsertMyConfig', () {
    test('envia o payload e devolve a marca salva', () async {
      final resultado = await repo((_) async => ok(marcaApi())).upsertMyConfig({
        'gym_name': 'Academia Titan',
        'app_name': 'Titan Fitness',
      });

      expect(jsonDecode(requisicoes.single.body)['app_name'], 'Titan Fitness');
      expect(resultado.getOrElse(() => throw StateError('x')).appName, 'Titan Fitness');
    });

    test('slug em uso devolve a mensagem do backend', () async {
      final resultado = await repo(
        (_) async => http.Response(
          jsonEncode({'error': {'code': 'CONFLICT', 'message': 'gym_slug already in use'}}),
          409,
        ),
      ).upsertMyConfig(const {});

      resultado.fold((f) => expect(f.message, 'gym_slug already in use'), (_) => fail('deveria falhar'));
    });

    test('resposta sem corpo de marca vira falha', () async {
      final resultado = await repo((_) async => ok('ok')).upsertMyConfig(const {});

      expect(resultado.isLeft(), isTrue);
    });
  });

  // ── Entidade ──

  group('GymBranding', () {
    test('campos ausentes viram vazio ou padrão', () {
      final marca = GymBranding.fromApi(const {});

      expect(marca.gymName, '');
      expect(marca.primaryColorHex, GymBranding.defaultPrimary);
      expect(marca.secondaryColorHex, GymBranding.defaultSecondary);
      expect(marca.logoUrl, isNull);
      expect(marca.isActive, isFalse);
    });

    test('url vazia vira null em vez de string vazia', () {
      // String vazia passaria por `!= null` e viraria um `Image.network('')`.
      final marca = GymBranding.fromApi({...marcaApi(), 'logo_url': '  '});

      expect(marca.logoUrl, isNull);
    });

    test('toApi devolve as chaves que a API espera', () {
      final json = GymBranding.fromApi(marcaApi()).toApi();

      expect(json['gym_slug'], 'academia-titan');
      expect(json['primary_color_hex'], '#0C6C76');
      expect(json['is_active'], isTrue);
    });

    test('a ida e a volta preservam os valores', () {
      final original = GymBranding.fromApi(marcaApi());
      final volta = GymBranding.fromApi(original.toApi());

      expect(volta.gymName, original.gymName);
      expect(volta.appName, original.appName);
      expect(volta.primaryColorHex, original.primaryColorHex);
      expect(volta.onboardingMessage, original.onboardingMessage);
    });
  });
}
