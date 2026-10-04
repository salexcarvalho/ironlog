/// Marca white-label de uma academia.
///
/// A feature não tinha camada de domínio: a tela lia `Map<String, dynamic>`
/// cru do `jsonDecode`, com as chaves da API dentro do `State`.
library;

class GymBranding {
  const GymBranding({
    this.gymName = '',
    this.gymSlug = '',
    this.appName = '',
    this.primaryColorHex = defaultPrimary,
    this.secondaryColorHex = defaultSecondary,
    this.logoUrl,
    this.supportUrl,
    this.onboardingMessage,
    this.isActive = false,
  });

  factory GymBranding.fromApi(Map<String, dynamic> json) => GymBranding(
        gymName: _texto(json['gym_name']),
        gymSlug: _texto(json['gym_slug']),
        appName: _texto(json['app_name']),
        primaryColorHex: _cor(json['primary_color_hex'], defaultPrimary),
        secondaryColorHex: _cor(json['secondary_color_hex'], defaultSecondary),
        logoUrl: _textoOuNulo(json['logo_url']),
        supportUrl: _textoOuNulo(json['support_url']),
        onboardingMessage: _textoOuNulo(json['onboarding_message']),
        isActive: json['is_active'] == true,
      );

  static const defaultPrimary = '#FF6B35';
  static const defaultSecondary = '#0B1220';

  final String gymName;
  final String gymSlug;
  final String appName;
  final String primaryColorHex;
  final String secondaryColorHex;
  final String? logoUrl;
  final String? supportUrl;
  final String? onboardingMessage;
  final bool isActive;

  Map<String, dynamic> toApi() => {
        'gym_name': gymName,
        'gym_slug': gymSlug,
        'app_name': appName,
        'primary_color_hex': primaryColorHex,
        'secondary_color_hex': secondaryColorHex,
        'logo_url': logoUrl,
        'support_url': supportUrl,
        'onboarding_message': onboardingMessage,
        'is_active': isActive,
      };
}

String _texto(Object? valor) => valor == null ? '' : valor.toString().trim();

String? _textoOuNulo(Object? valor) {
  final texto = _texto(valor);
  return texto.isEmpty ? null : texto;
}

/// Normaliza para maiúsculas e recusa o que não for `#RRGGBB`.
///
/// A tela pinta a prévia com este valor; um formato diferente viraria uma cor
/// preta silenciosa em vez do laranja padrão.
String _cor(Object? valor, String padrao) {
  final texto = _texto(valor).toUpperCase();
  return RegExp(r'^#[0-9A-F]{6}$').hasMatch(texto) ? texto : padrao;
}
