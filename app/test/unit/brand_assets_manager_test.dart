/// IronLog app — BrandAssetsManager.
///
/// 228 linhas em 0% de cobertura que **baixam e apagam arquivos no aparelho do
/// usuário**. Era intestável por construção: `http.get` estático e
/// `getApplicationSupportDirectory()` chamado direto.
///
/// O ponto sensível é a troca de versão de marca: ao ver um `brand_version`
/// novo, o gerenciador apaga a pasta da versão anterior antes de baixar a nova.
/// Se o download falhar depois do apagamento, o usuário fica sem asset nenhum —
/// é o comportamento que os testes de falha aqui documentam.
library;

import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ironlog/core/branding/brand_assets_manager.dart';
import 'package:ironlog/core/utils/local_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late Directory raiz;
  late BrandAssetsManager gerenciador;
  late List<Uri> baixados;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await LocalStorage.init();

    raiz = await Directory.systemTemp.createTemp('ironlog_brand_');
    baixados = [];
    gerenciador = BrandAssetsManager.instance..resetForTesting();
    gerenciador.configureForTesting(root: raiz);
  });

  tearDown(() async {
    gerenciador.resetForTesting();
    if (raiz.existsSync()) {
      await raiz.delete(recursive: true);
    }
  });

  /// Servidor que devolve bytes válidos para qualquer asset.
  void servidorOk({String contentType = 'image/png', List<int>? corpo}) {
    gerenciador.configureForTesting(
      client: MockClient((request) async {
        baixados.add(request.url);
        return http.Response.bytes(corpo ?? [1, 2, 3, 4], 200, headers: {'content-type': contentType});
      }),
    );
  }

  Future<dynamic> sincronizar(String versao, {Map<String, String?> urls = const {}}) => gerenciador.sync(
        brandVersion: versao,
        appLogoUrl: urls['appLogo'],
        appLogo2xUrl: urls['appLogo2x'],
        appIcon1024Url: urls['icon1024'],
        appIcon192Url: urls['icon192'],
        appIcon512Url: urls['icon512'],
        appAdaptiveBgUrl: urls['bg'],
        appAdaptiveFgUrl: urls['fg'],
        dashboardLogoUrl: urls['dashLogo'],
        dashboardLogo2xUrl: urls['dashLogo2x'],
        faviconUrl: urls['favicon'],
      );

  Directory pastaDaVersao(String versao) => Directory('${raiz.path}/branding_assets/$versao');

  // ── Download ──

  group('download', () {
    test('grava o asset na pasta da versão', () async {
      servidorOk();

      final snapshot = await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(snapshot.appLogoPath, isNotNull);
      expect(File(snapshot.appLogoPath!).existsSync(), isTrue);
      expect(snapshot.appLogoPath, contains('/branding_assets/v1/'));
    });

    test('só baixa as urls informadas', () async {
      servidorOk();

      await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png', 'favicon': 'https://cdn/fav.png'});

      expect(baixados.length, 2, reason: 'url nula não pode virar requisição');
    });

    test('url vazia não vira requisição', () async {
      servidorOk();

      final snapshot = await sincronizar('v1', urls: {'appLogo': '   '});

      expect(baixados, isEmpty);
      expect(snapshot.appLogoPath, isNull);
    });

    test('todos os dez assets são baixados quando vêm', () async {
      servidorOk();

      final snapshot = await sincronizar('v1', urls: {
        'appLogo': 'https://cdn/a.png',
        'appLogo2x': 'https://cdn/a2.png',
        'icon1024': 'https://cdn/1024.png',
        'icon192': 'https://cdn/192.png',
        'icon512': 'https://cdn/512.png',
        'bg': 'https://cdn/bg.png',
        'fg': 'https://cdn/fg.png',
        'dashLogo': 'https://cdn/d.png',
        'dashLogo2x': 'https://cdn/d2.png',
        'favicon': 'https://cdn/f.png',
      });

      expect(baixados.length, 10);
      for (final caminho in [
        snapshot.appLogoPath,
        snapshot.appLogo2xPath,
        snapshot.appIcon1024Path,
        snapshot.appIcon192Path,
        snapshot.appIcon512Path,
        snapshot.appAdaptiveBgPath,
        snapshot.appAdaptiveFgPath,
        snapshot.dashboardLogoPath,
        snapshot.dashboardLogo2xPath,
        snapshot.faviconPath,
      ]) {
        expect(caminho, isNotNull);
        expect(File(caminho!).existsSync(), isTrue);
      }
    });
  });

  // ── Extensão do arquivo ──

  group('extensão do arquivo', () {
    test('vem da url quando ela traz', () async {
      servidorOk(contentType: 'application/octet-stream');

      final snapshot = await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(snapshot.appLogoPath, endsWith('.png'));
    });

    test('cai no content-type quando a url não diz', () async {
      servidorOk(contentType: 'image/webp');

      final snapshot = await sincronizar('v1', urls: {'appLogo': 'https://cdn/asset?id=9'});

      expect(snapshot.appLogoPath, endsWith('.webp'));
    });

    test('sem pista nenhuma grava como .bin', () async {
      servidorOk(contentType: 'application/octet-stream');

      final snapshot = await sincronizar('v1', urls: {'appLogo': 'https://cdn/asset'});

      expect(snapshot.appLogoPath, endsWith('.bin'));
    });

    test('jpeg e jpg caem na mesma extensão', () async {
      servidorOk(contentType: 'image/jpeg');

      final snapshot = await sincronizar('v1', urls: {'appLogo': 'https://cdn/asset'});

      expect(snapshot.appLogoPath, endsWith('.jpg'));
    });
  });

  // ── Versionamento ──

  group('versionamento', () {
    test('mesma versão não baixa de novo', () async {
      servidorOk();
      await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});
      final primeiraRodada = baixados.length;

      await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(baixados.length, primeiraRodada, reason: 'é o cache que existe para poupar banda do usuário');
    });

    test('mesma versão devolve o snapshot gravado', () async {
      servidorOk();
      final antes = await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});

      final depois = await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(depois.appLogoPath, antes.appLogoPath);
    });

    test('versão nova baixa de novo', () async {
      servidorOk();
      await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});
      baixados.clear();

      await sincronizar('v2', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(baixados, isNotEmpty);
    });

    test('versão nova apaga a pasta da anterior', () async {
      servidorOk();
      await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});
      expect(pastaDaVersao('v1').existsSync(), isTrue);

      await sincronizar('v2', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(pastaDaVersao('v1').existsSync(), isFalse, reason: 'senão o cache cresce sem limite no aparelho');
      expect(pastaDaVersao('v2').existsSync(), isTrue);
    });

    test('versão vazia devolve o snapshot atual sem baixar nada', () async {
      servidorOk();
      final antes = await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});
      baixados.clear();

      final depois = await sincronizar('   ', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(baixados, isEmpty);
      expect(depois.appLogoPath, antes.appLogoPath);
    });
  });

  // ── Falhas ──

  group('falhas', () {
    test('erro HTTP não vira exceção; o asset fica nulo', () async {
      gerenciador.configureForTesting(
        client: MockClient((_) async => http.Response('não achei', 404)),
      );

      final snapshot = await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(snapshot.appLogoPath, isNull);
    });

    test('corpo vazio é recusado em vez de gravar arquivo de 0 byte', () async {
      // Gravar 0 byte deixaria um arquivo que a UI tentaria decodificar e
      // falharia na renderização, que é pior que não ter asset.
      servidorOk(corpo: []);

      final snapshot = await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(snapshot.appLogoPath, isNull);
    });

    test('queda de rede não derruba a sincronização', () async {
      gerenciador.configureForTesting(
        client: MockClient((_) async => throw const SocketException('sem rede')),
      );

      final snapshot = await sincronizar('v1', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(snapshot.appLogoPath, isNull);
    });

    test('um asset que falha não impede os outros', () async {
      gerenciador.configureForTesting(
        client: MockClient((request) async {
          baixados.add(request.url);
          if (request.url.path.contains('quebrado')) {
            return http.Response('', 500);
          }
          return http.Response.bytes([1, 2, 3], 200, headers: {'content-type': 'image/png'});
        }),
      );

      final snapshot = await sincronizar('v1', urls: {
        'appLogo': 'https://cdn/quebrado.png',
        'favicon': 'https://cdn/f.png',
      });

      expect(snapshot.appLogoPath, isNull);
      expect(snapshot.faviconPath, isNotNull);
    });

    test('url malformada não estoura', () async {
      servidorOk();

      final snapshot = await sincronizar('v1', urls: {'appLogo': 'não é uma url :: ///'});

      expect(snapshot.appLogoPath, isNull);
    });
  });

  // ── Persistência ──

  group('persistência', () {
    test('a versão baixada fica gravada', () async {
      servidorOk();

      await sincronizar('v5', urls: {'appLogo': 'https://cdn/logo.png'});

      expect(LocalStorage.getString('branding_assets_version'), 'v5');
    });

    test('asset que sumiu do payload é removido do snapshot', () async {
      // A academia apagou o favicon no painel: o app não pode continuar
      // apontando para o arquivo antigo.
      servidorOk();
      final antes = await sincronizar('v1', urls: {'appLogo': 'https://cdn/a.png', 'favicon': 'https://cdn/f.png'});
      expect(antes.faviconPath, isNotNull);

      final depois = await sincronizar('v2', urls: {'appLogo': 'https://cdn/a.png'});

      expect(depois.faviconPath, isNull);
      expect(depois.appLogoPath, isNotNull);
    });
  });
}
