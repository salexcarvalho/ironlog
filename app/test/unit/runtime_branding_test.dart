/// IronLog app — RuntimeBranding, o que decide a marca que o usuário vê.
///
/// `lib/core/branding` estava em 7% de cobertura. Este arquivo é o parser da
/// resposta de `/branding/current`: ele decide, campo a campo, se o app mostra
/// a marca da academia ou cai no padrão do IronLog.
///
/// Todo o desenho aqui é de degradação silenciosa — campo vazio vira `null`,
/// cor malformada vira laranja padrão, nada levanta erro. Isso é correto para
/// não derrubar o boot do app, mas significa que **um erro de contrato com a
/// API não produz sintoma nenhum além de "a marca sumiu"**. Estes testes são a
/// rede que faltava debaixo desse desenho.
library;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/core/branding/iron_branding.dart';
import 'package:ironlog/core/branding/runtime_branding.dart';

void main() {
  Map<String, dynamic> payload({
    String? appName = 'Titan Fitness',
    String? primary = '#0C6C76',
    String? secondary = '#1A2B3C',
    Map<String, dynamic> extras = const {},
  }) =>
      {
        if (appName != null) 'app_name': appName,
        if (primary != null) 'primary_color_hex': primary,
        if (secondary != null) 'secondary_color_hex': secondary,
        ...extras,
      };

  // ── Fallback ──

  group('fallback', () {
    test('usa o nome e as cores do IronLog', () {
      final marca = RuntimeBranding.fallback();

      expect(marca.appName, IronBranding.appName);
      expect(marca.primaryColorHex, '#FF6B35');
      expect(marca.secondaryColorHex, '#0B1220');
    });

    test('não inventa academia', () {
      final marca = RuntimeBranding.fallback();

      expect(marca.gymId, isNull);
      expect(marca.gymName, isNull);
      expect(marca.gymSlug, isNull);
    });

    test('começa na versão v1', () {
      expect(RuntimeBranding.fallback().brandVersion, 'v1');
    });

    test('não tem asset em cache', () {
      final marca = RuntimeBranding.fallback();

      expect(marca.cachedAppLogoPath, isNull);
      expect(marca.cachedFaviconPath, isNull);
    });
  });

  // ── Cores ──

  group('cores', () {
    test('hex válido vira Color opaca', () {
      final marca = RuntimeBranding.fromApiPayload(payload());

      expect(marca.primaryColor, const Color(0xFF0C6C76));
    });

    test('hex minúsculo é aceito e normalizado', () {
      final marca = RuntimeBranding.fromApiPayload(payload(primary: '#abcdef'));

      expect(marca.primaryColorHex, '#ABCDEF');
      expect(marca.primaryColor, const Color(0xFFABCDEF));
    });

    test('espaço em volta não invalida a cor', () {
      final marca = RuntimeBranding.fromApiPayload(payload(primary: '  #0C6C76  '));

      expect(marca.primaryColor, const Color(0xFF0C6C76));
    });

    const invalidas = {
      'sem cerquilha': '0C6C76',
      'formato curto': '#FFF',
      'com alfa': '#FF0C6C76',
      'caractere fora do hex': '#GGGGGG',
      'vazio': '',
      'nome de cor': 'vermelho',
    };

    invalidas.forEach((rotulo, valor) {
      test('cor inválida cai no padrão: $rotulo', () {
        final marca = RuntimeBranding.fromApiPayload(payload(primary: valor));

        expect(marca.primaryColorHex, '#FF6B35', reason: 'valor recusado: "$valor"');
        expect(marca.primaryColor, IronBrandColors.primary);
      });
    });

    test('a secundária cai no próprio padrão, não no da primária', () {
      final marca = RuntimeBranding.fromApiPayload(payload(secondary: 'quebrado'));

      expect(marca.secondaryColorHex, '#0B1220');
      // O parser recebe o hex já saneado, então devolve a própria cor padrão
      // da secundária — não a primária nem a `primaryLight`.
      expect(marca.secondaryColor, const Color(0xFF0B1220));
    });

    test('construção direta com hex inválido usa o fallback do parser', () {
      // `fromApiPayload` já saneia, mas nada impede montar a marca à mão —
      // é o caminho que a fixture de teste e um `copyWith` mal informado
      // seguem, e ele não pode estourar.
      const marca = RuntimeBranding(
        appName: 'X',
        primaryColorHex: 'não é hex',
        secondaryColorHex: '#ZZZZZZ',
      );

      expect(marca.primaryColor, IronBrandColors.primary);
      expect(marca.secondaryColor, IronBrandColors.primaryLight);
    });

    test('uma cor inválida não contamina a outra', () {
      final marca = RuntimeBranding.fromApiPayload(payload(primary: 'quebrado'));

      expect(marca.primaryColorHex, '#FF6B35');
      expect(marca.secondaryColorHex, '#1A2B3C');
    });
  });

  // ── Nome ──

  group('nome do app', () {
    test('nome da academia é usado quando vem', () {
      expect(RuntimeBranding.fromApiPayload(payload()).appName, 'Titan Fitness');
    });

    test('nome vazio cai no IronLog', () {
      expect(RuntimeBranding.fromApiPayload(payload(appName: '')).appName, IronBranding.appName);
    });

    test('nome só com espaço cai no IronLog', () {
      expect(RuntimeBranding.fromApiPayload(payload(appName: '   ')).appName, IronBranding.appName);
    });

    test('campo ausente cai no IronLog', () {
      expect(RuntimeBranding.fromApiPayload(payload(appName: null)).appName, IronBranding.appName);
    });
  });

  // ── Campos opcionais ──

  group('campos opcionais', () {
    test('urls vazias viram null em vez de string vazia', () {
      // Uma string vazia passaria por `!= null` na UI e viraria um
      // `Image.network('')`, que falha em tempo de renderização.
      final marca = RuntimeBranding.fromApiPayload(
        payload(extras: {'logo_url': '', 'support_url': '   ', 'onboarding_message': ''}),
      );

      expect(marca.logoUrl, isNull);
      expect(marca.supportUrl, isNull);
      expect(marca.onboardingMessage, isNull);
    });

    test('identificação da academia vazia vira null', () {
      final marca = RuntimeBranding.fromApiPayload(
        payload(extras: {'gym_id': '', 'gym_name': '  ', 'gym_slug': ''}),
      );

      expect(marca.gymId, isNull);
      expect(marca.gymName, isNull);
      expect(marca.gymSlug, isNull);
    });

    test('identificação da academia é preservada quando vem', () {
      final marca = RuntimeBranding.fromApiPayload(
        payload(extras: {'gym_id': 'gym_1', 'gym_name': 'Titan', 'gym_slug': 'titan'}),
      );

      expect(marca.gymId, 'gym_1');
      expect(marca.gymName, 'Titan');
      expect(marca.gymSlug, 'titan');
    });

    test('payload sem nenhum campo opcional não estoura', () {
      final marca = RuntimeBranding.fromApiPayload({});

      expect(marca.appName, IronBranding.appName);
      expect(marca.logoUrl, isNull);
      expect(marca.brandVersion, 'v1');
    });
  });

  // ── Assets ──

  group('assets', () {
    const urls = {
      'dashboard_logo_url': 'https://cdn/d.png',
      'dashboard_logo_2x_url': 'https://cdn/d@2x.png',
      'favicon_url': 'https://cdn/f.png',
      'app_logo_url': 'https://cdn/a.png',
      'app_logo_2x_url': 'https://cdn/a@2x.png',
      'app_icon_1024_url': 'https://cdn/1024.png',
      'app_icon_192_url': 'https://cdn/192.png',
      'app_icon_512_url': 'https://cdn/512.png',
      'app_adaptive_bg_url': 'https://cdn/bg.png',
      'app_adaptive_fg_url': 'https://cdn/fg.png',
    };

    test('todas as urls de asset são lidas', () {
      final marca = RuntimeBranding.fromApiPayload(payload(extras: urls));

      expect(marca.dashboardLogoUrl, urls['dashboard_logo_url']);
      expect(marca.dashboardLogo2xUrl, urls['dashboard_logo_2x_url']);
      expect(marca.faviconUrl, urls['favicon_url']);
      expect(marca.appLogoUrl, urls['app_logo_url']);
      expect(marca.appLogo2xUrl, urls['app_logo_2x_url']);
      expect(marca.appIcon1024Url, urls['app_icon_1024_url']);
      expect(marca.appIcon192Url, urls['app_icon_192_url']);
      expect(marca.appIcon512Url, urls['app_icon_512_url']);
      expect(marca.appAdaptiveBgUrl, urls['app_adaptive_bg_url']);
      expect(marca.appAdaptiveFgUrl, urls['app_adaptive_fg_url']);
    });

    test('asset ausente vira null sem afetar os outros', () {
      final parcial = Map<String, dynamic>.from(urls)..remove('favicon_url');
      final marca = RuntimeBranding.fromApiPayload(payload(extras: parcial));

      expect(marca.faviconUrl, isNull);
      expect(marca.appLogoUrl, isNotNull);
    });
  });

  // ── Versão ──

  group('brandVersion', () {
    test('versão do servidor é preservada', () {
      final marca = RuntimeBranding.fromApiPayload(payload(extras: {'brand_version': 'v7'}));

      expect(marca.brandVersion, 'v7');
    });

    test('versão vazia vira v1', () {
      // `BrandAssetsManager.sync` compara esta string com a gravada; string
      // vazia devolveria o snapshot antigo sem baixar nada.
      final marca = RuntimeBranding.fromApiPayload(payload(extras: {'brand_version': '  '}));

      expect(marca.brandVersion, 'v1');
    });
  });

  // ── copyWith ──

  group('copyWith', () {
    test('sem argumento não muda nada', () {
      final antes = RuntimeBranding.fromApiPayload(payload(extras: {'gym_id': 'gym_1'}));
      final depois = antes.copyWith();

      expect(depois.appName, antes.appName);
      expect(depois.primaryColorHex, antes.primaryColorHex);
      expect(depois.gymId, antes.gymId);
      expect(depois.brandVersion, antes.brandVersion);
    });

    test('troca só o campo informado', () {
      final antes = RuntimeBranding.fromApiPayload(payload());
      final depois = antes.copyWith(appName: 'Outro');

      expect(depois.appName, 'Outro');
      expect(depois.primaryColorHex, antes.primaryColorHex);
    });

    test('grava os caminhos de cache preservando o resto', () {
      // É o que o notifier faz depois de `BrandAssetsManager.sync`.
      final antes = RuntimeBranding.fromApiPayload(payload(extras: {'app_logo_url': 'https://cdn/a.png'}));
      final depois = antes.copyWith(
        cachedAppLogoPath: '/tmp/v1/app-logo.png',
        cachedFaviconPath: '/tmp/v1/favicon.png',
      );

      expect(depois.cachedAppLogoPath, '/tmp/v1/app-logo.png');
      expect(depois.cachedFaviconPath, '/tmp/v1/favicon.png');
      expect(depois.appLogoUrl, 'https://cdn/a.png', reason: 'a url remota não pode se perder no caminho');
      expect(depois.appName, antes.appName);
    });
  });

  // ── Payload real da API ──

  test('payload igual ao que /branding/current devolve é lido por inteiro', () {
    // Espelha a resposta real do endpoint. Se a API renomear um campo, este
    // teste é o único lugar do app que percebe — na tela o sintoma seria
    // apenas "a marca voltou para o padrão".
    final marca = RuntimeBranding.fromApiPayload(const {
      'gym_id': 'gym_2fb0ab470d87',
      'gym_slug': 'academia-titan',
      'gym_name': 'Academia Titan',
      'app_name': 'Titan Fitness',
      'primary_color_hex': '#0C6C76',
      'secondary_color_hex': '#1A2B3C',
      'logo_url': 'https://cdn/logo.png',
      'support_url': 'https://titan.example/suporte',
      'onboarding_message': 'Bem-vindo à Titan',
      'dashboard_logo_url': 'https://cdn/d.png',
      'dashboard_logo_2x_url': 'https://cdn/d@2x.png',
      'favicon_url': 'https://cdn/f.png',
      'app_logo_url': 'https://cdn/a.png',
      'app_logo_2x_url': 'https://cdn/a@2x.png',
      'app_icon_1024_url': 'https://cdn/1024.png',
      'app_icon_192_url': 'https://cdn/192.png',
      'app_icon_512_url': 'https://cdn/512.png',
      'app_adaptive_bg_url': 'https://cdn/bg.png',
      'app_adaptive_fg_url': 'https://cdn/fg.png',
      'brand_version': 'v3',
    });

    expect(marca.appName, 'Titan Fitness');
    expect(marca.gymSlug, 'academia-titan');
    expect(marca.primaryColor, const Color(0xFF0C6C76));
    expect(marca.supportUrl, 'https://titan.example/suporte');
    expect(marca.onboardingMessage, 'Bem-vindo à Titan');
    expect(marca.brandVersion, 'v3');
    expect(marca.appIcon512Url, 'https://cdn/512.png');
  });
}
