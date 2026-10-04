/// IronLog app — repositório do marketplace.
///
/// A feature não tinha camada de dados: `marketplace_screen.dart` e
/// `professional_dashboard_screen.dart` chamavam `http.get` direto de dentro
/// do `State`, cada uma com sua cópia de `_buildUri` e `_headers`.
///
/// Isso viola `APP_PLAN.md` §5.1, que define
/// Presentation → Domain → Data → Infrastructure, e contraria o motivo pelo
/// qual `ARCHITECTURE.md` ADR-004 escolheu Clean Architecture — "Testable,
/// maintainable, scalable". Não por coincidência, eram os dois arquivos de
/// pior cobertura do app: HTTP embutido na tela não é exercitável.
///
/// `marketplace` e `whitelabel` eram as únicas features sem `domain/` e
/// `data/`; todas as outras seguem as três camadas.
library;

import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ironlog/core/errors/failures.dart';
import 'package:ironlog/features/marketplace/data/repositories/marketplace_repository_impl.dart';
import 'package:ironlog/features/marketplace/domain/entities/professional.dart';

void main() {
  late List<http.Request> requisicoes;

  setUp(() => requisicoes = []);

  MarketplaceRepositoryImpl repo(
    Future<http.Response> Function(http.Request) responder, {
    String? baseUrl = 'https://api.exemplo',
    String? token = 'token-123',
  }) =>
      MarketplaceRepositoryImpl(
        baseUrl: baseUrl,
        tokenProvider: () => token,
        client: MockClient((request) async {
          requisicoes.add(request);
          return responder(request);
        }),
      );

  http.Response ok(Object corpo) =>
      http.Response(jsonEncode({'success': true, 'data': corpo}), 200);

  Map<String, dynamic> perfilApi({
    String id = 'prof_1',
    String nome = 'Ana Treinadora',
    double nota = 4.5,
    int avaliacoes = 12,
  }) =>
      {
        'id': id,
        'user_id': 'usr_1',
        'display_name': nome,
        'headline': 'Treinadora de força',
        'specialties': ['Hipertrofia', 'Powerlifting'],
        'service_modes': ['online'],
        'city': 'São Paulo',
        'state': 'SP',
        'years_experience': 8,
        'session_price_brl': 150,
        'rating_avg': nota,
        'rating_count': avaliacoes,
        'is_active': true,
        'user': {'id': 'usr_1', 'name': 'Ana', 'avatar_url': 'https://cdn/a.png'},
      };

  // ── Listagem ──

  group('listProfessionals', () {
    test('converte o envelope em entidades', () async {
      final resultado = await repo((_) async => ok([perfilApi()])).listProfessionals();

      final lista = resultado.getOrElse(() => throw StateError('esperava Right'));
      expect(lista.single.displayName, 'Ana Treinadora');
      expect(lista.single.specialties, ['Hipertrofia', 'Powerlifting']);
      expect(lista.single.ratingAvg, 4.5);
      expect(lista.single.userName, 'Ana');
    });

    test('manda o token no header', () async {
      await repo((_) async => ok(const [])).listProfessionals();

      expect(requisicoes.single.headers['Authorization'], 'Bearer token-123');
    });

    test('busca vazia não vira parâmetro', () async {
      await repo((_) async => ok(const [])).listProfessionals(query: '   ');

      expect(requisicoes.single.url.queryParameters.containsKey('q'), isFalse);
    });

    test('especialidade "all" não vira filtro', () async {
      // É o valor do chip "Todas" na tela; mandá-lo filtraria por uma
      // especialidade chamada literalmente "all".
      await repo((_) async => ok(const [])).listProfessionals(specialty: 'all');

      expect(requisicoes.single.url.queryParameters.containsKey('specialty'), isFalse);
    });

    test('busca e especialidade viram parâmetros quando informados', () async {
      await repo((_) async => ok(const [])).listProfessionals(query: 'ana', specialty: 'Hipertrofia');

      final params = requisicoes.single.url.queryParameters;
      expect(params['q'], 'ana');
      expect(params['specialty'], 'Hipertrofia');
    });

    test('aceita resposta paginada com items', () async {
      final resultado = await repo(
        (_) async => ok({'items': [perfilApi()], 'total': 1}),
      ).listProfessionals();

      expect(resultado.getOrElse(() => throw StateError('esperava Right')).length, 1);
    });

    test('erro HTTP vira falha com a mensagem do backend', () async {
      final resultado = await repo(
        (_) async => http.Response(
          jsonEncode({'success': false, 'error': {'code': 'X', 'message': 'Vitrine indisponível'}}),
          503,
        ),
      ).listProfessionals();

      resultado.fold((f) => expect(f.message, 'Vitrine indisponível'), (_) => fail('deveria falhar'));
    });

    test('corpo não-JSON no erro cai na mensagem padrão', () async {
      final resultado = await repo((_) async => http.Response('<html>502</html>', 502)).listProfessionals();

      resultado.fold((f) => expect(f.message, contains('502')), (_) => fail('deveria falhar'));
    });

    test('queda de rede vira NetworkFailure', () async {
      final resultado = await repo((_) async => throw Exception('sem rede')).listProfessionals();

      resultado.fold((f) => expect(f, isA<NetworkFailure>()), (_) => fail('deveria falhar'));
    });

    test('sem baseUrl a falha é explícita, não uma URL inválida', () async {
      final resultado = await repo((_) async => ok(const []), baseUrl: '').listProfessionals();

      expect(requisicoes, isEmpty);
      resultado.fold((f) => expect(f, isA<ValidationFailure>()), (_) => fail('deveria falhar'));
    });

    test('baseUrl que já termina em /api/v1 não é duplicada', () async {
      await repo((_) async => ok(const []), baseUrl: 'https://api.exemplo/api/v1').listProfessionals();

      expect(requisicoes.single.url.path, '/api/v1/marketplace/professionals');
    });

    test('barra final na baseUrl não gera caminho com barra dupla', () async {
      await repo((_) async => ok(const []), baseUrl: 'https://api.exemplo/').listProfessionals();

      expect(requisicoes.single.url.path, '/api/v1/marketplace/professionals');
    });
  });

  // ── Perfil próprio ──

  group('getMyProfile', () {
    test('404 significa "ainda não criou perfil", não erro', () async {
      // A tela usa isso para decidir entre o formulário de criação e o de
      // edição; tratar como falha mostraria erro para quem só não tem perfil.
      final resultado = await repo((_) async => http.Response('', 404)).getMyProfile();

      expect(resultado.getOrElse(() => throw StateError('esperava Right')), isNull);
    });

    test('perfil existente vira entidade', () async {
      final resultado = await repo((_) async => ok(perfilApi())).getMyProfile();

      expect(resultado.getOrElse(() => throw StateError('esperava Right'))!.id, 'prof_1');
    });

    test('401 continua sendo falha', () async {
      final resultado = await repo((_) async => http.Response('', 401)).getMyProfile();

      expect(resultado.isLeft(), isTrue);
    });
  });

  group('upsertMyProfile', () {
    test('envia o corpo como JSON e devolve a entidade salva', () async {
      final resultado = await repo((_) async => ok(perfilApi(nome: 'Novo Nome'))).upsertMyProfile({
        'display_name': 'Novo Nome',
        'specialties': ['Hipertrofia'],
      });

      expect(jsonDecode(requisicoes.single.body)['display_name'], 'Novo Nome');
      expect(resultado.getOrElse(() => throw StateError('esperava Right')).displayName, 'Novo Nome');
    });

    test('201 também é sucesso', () async {
      final resultado = await repo(
        (_) async => http.Response(jsonEncode({'data': perfilApi()}), 201),
      ).upsertMyProfile(const {});

      expect(resultado.isRight(), isTrue);
    });

    test('resposta sem corpo de perfil vira falha em vez de entidade vazia', () async {
      final resultado = await repo((_) async => ok('ok')).upsertMyProfile(const {});

      expect(resultado.isLeft(), isTrue);
    });
  });

  // ── Avaliações ──

  group('listReviews', () {
    Map<String, dynamic> pagina({int total = 1}) => {
          'items': [
            {
              'id': 'rev_1',
              'rating': 5,
              'comment': 'Excelente',
              'created_at': '2026-08-20T10:00:00.000Z',
              'author': {'id': 'u', 'name': 'Cliente', 'avatar_url': null},
            },
          ],
          'total': total,
          'rating_avg': 4.8,
          'rating_count': total,
        };

    test('converte a página e o agregado', () async {
      final resultado = await repo((_) async => ok(pagina(total: 7))).listReviews('prof_1');

      final p = resultado.getOrElse(() => throw StateError('esperava Right'));
      expect(p.total, 7);
      expect(p.ratingAvg, 4.8);
      expect(p.items.single.comment, 'Excelente');
      expect(p.items.single.authorName, 'Cliente');
    });

    test('manda paginação na URL', () async {
      await repo((_) async => ok(pagina())).listReviews('prof_1', page: 3, pageSize: 5);

      final params = requisicoes.single.url.queryParameters;
      expect(params['page'], '3');
      expect(params['page_size'], '5');
    });

    test('profissional inexistente vira NotFoundFailure', () async {
      final resultado = await repo((_) async => http.Response('', 404)).listReviews('prof_x');

      resultado.fold((f) => expect(f, isA<NotFoundFailure>()), (_) => fail('deveria falhar'));
    });

    test('página vazia não estoura', () async {
      final resultado = await repo(
        (_) async => ok({'items': [], 'total': 0, 'rating_avg': 0, 'rating_count': 0}),
      ).listReviews('prof_1');

      expect(resultado.getOrElse(() => throw StateError('esperava Right')).items, isEmpty);
    });

    test('data malformada não derruba a lista', () async {
      final resultado = await repo(
        (_) async => ok({
          'items': [
            {'id': 'r', 'rating': 4, 'created_at': 'não é data'},
          ],
          'total': 1,
        }),
      ).listReviews('prof_1');

      expect(resultado.isRight(), isTrue);
    });
  });

  group('submitReview', () {
    test('envia nota e comentário', () async {
      await repo(
        (_) async => ok({'id': 'rev_1', 'rating': 5, 'comment': 'Top', 'created_at': '2026-08-20T10:00:00Z'}),
      ).submitReview('prof_1', rating: 5, comment: 'Top');

      final corpo = jsonDecode(requisicoes.single.body);
      expect(corpo['rating'], 5);
      expect(corpo['comment'], 'Top');
    });

    test('nota fora de 1 a 5 é recusada antes de chegar na rede', () async {
      for (final nota in [0, 6, -3, 99]) {
        final resultado = await repo((_) async => ok(const {})).submitReview('prof_1', rating: nota);

        expect(resultado.isLeft(), isTrue, reason: 'nota $nota passou');
      }
      expect(requisicoes, isEmpty, reason: 'validar no cliente poupa uma ida à rede');
    });

    test('403 vira mensagem que explica a regra, não "erro 403"', () async {
      // O backend só aceita avaliação de quem teve consultoria. A tela precisa
      // dizer isso ao usuário.
      final resultado = await repo((_) async => http.Response('', 403)).submitReview('prof_1', rating: 5);

      resultado.fold(
        (f) => expect(f.message, contains('consultoria')),
        (_) => fail('deveria falhar'),
      );
    });

    test('erro do servidor preserva a mensagem dele', () async {
      final resultado = await repo(
        (_) async => http.Response(
          jsonEncode({'error': {'code': 'X', 'message': 'Você não pode avaliar o próprio perfil'}}),
          400,
        ),
      ).submitReview('prof_1', rating: 5);

      resultado.fold(
        (f) => expect(f.message, 'Você não pode avaliar o próprio perfil'),
        (_) => fail('deveria falhar'),
      );
    });
  });

  // ── Entidade ──

  group('Professional', () {
    test('localização junta cidade e estado sem vírgula solta', () {
      expect(Professional.fromApi(perfilApi()).location, 'São Paulo, SP');
      expect(Professional.fromApi({...perfilApi(), 'state': null}).location, 'São Paulo');
      expect(Professional.fromApi({...perfilApi(), 'city': null, 'state': null}).location, '');
    });

    test('hasRating separa "sem avaliação" de "nota zero"', () {
      // Exibir "0,0 ★" para quem nunca foi avaliado é pior que não exibir nada.
      expect(Professional.fromApi(perfilApi(avaliacoes: 0)).hasRating, isFalse);
      expect(Professional.fromApi(perfilApi(avaliacoes: 1)).hasRating, isTrue);
    });

    test('preço inteiro do JSON vira double', () {
      final p = Professional.fromApi({...perfilApi(), 'session_price_brl': 150});

      expect(p.sessionPriceBrl, isA<double>());
      expect(p.sessionPriceBrl, 150.0);
    });

    test('campos ausentes não estouram', () {
      final p = Professional.fromApi(const {'id': 'x'});

      expect(p.displayName, 'Profissional');
      expect(p.specialties, isEmpty);
      expect(p.ratingAvg, 0);
      expect(p.isActive, isTrue);
    });

    test('lista com item não-string é filtrada', () {
      final p = Professional.fromApi({...perfilApi(), 'specialties': ['Força', null, '', 42]});

      expect(p.specialties, ['Força', '42']);
    });
  });
}
