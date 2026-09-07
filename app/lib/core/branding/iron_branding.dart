import 'package:flutter/material.dart';

/// Central place to customize app branding.
///
/// Edit only this file to quickly change:
/// - app name
/// - logo/icon assets
/// - core color palette
/// - default exercise icon symbols
class IronBranding {
  IronBranding._();

  static const appName = 'IronLog';
  static const appSlug = 'ironlog';
  static const premiumName = '$appName Premium';
  static const socialHashtag = '#IronLog';
  static const premiumMonthlyProductId = 'ironlog_premium_monthly';
  static const premiumAnnualProductId = 'ironlog_premium_annual';

  static String premiumNameFor(String appName) => '${_cleanName(appName)} Premium';

  /// Aviso aceito no onboarding e repetido no perfil (`PDR.md` FR-080/081/082).
  ///
  /// A última frase dizia "os dados são armazenados localmente no seu
  /// dispositivo", e isso deixou de ser verdade: no plano Premium o app envia
  /// os treinos para a conta na nuvem ao fim de cada sessão
  /// (`CloudBackupService.enviarPendentes`), e nome e e-mail vão para o
  /// servidor já no cadastro. Consentimento que descreve errado o tratamento
  /// do dado não vale como consentimento.
  static String disclaimerLongFor(String appName) {
    final name = _cleanName(appName);
    return 'O $name é um aplicativo de registro de treinos e NÃO substitui '
        'orientação profissional. Consulte sempre um profissional de educação '
        'física antes de iniciar qualquer programa de exercícios. Respeite '
        'seus limites e não execute movimentos que causem dor. Seus treinos '
        'ficam salvos no aparelho e, no plano Premium, também são enviados '
        'para a sua conta na nuvem.';
  }

  static String disclaimerShortFor(String appName) {
    final name = _cleanName(appName);
    return 'O $name é um app de registro de treinos e NÃO substitui orientação '
        'profissional. Consulte um profissional de educação física antes de '
        'iniciar qualquer programa de exercícios.';
  }

  static String appVersionLabelFor(String appName, {String version = 'v1.0.0'}) {
    final name = _cleanName(appName);
    return '$name $version';
  }

  static String _cleanName(String appName) {
    final trimmed = appName.trim();
    return trimmed.isEmpty ? IronBranding.appName : trimmed;
  }

  static const disclaimerLong =
      'O $appName é um aplicativo de registro de treinos e NÃO substitui '
      'orientação profissional. Consulte sempre um profissional de educação '
      'física antes de iniciar qualquer programa de exercícios. Respeite '
      'seus limites e não execute movimentos que causem dor. Seus treinos '
      'ficam salvos no aparelho e, no plano Premium, também são enviados '
      'para a sua conta na nuvem.';

  static const disclaimerShort =
      'O $appName é um app de registro de treinos e NÃO substitui orientação '
      'profissional. Consulte um profissional de educação física antes de '
      'iniciar qualquer programa de exercícios.';

  static const appVersionLabel = '$appName v1.0.0';
}

class IronBrandAssets {
  IronBrandAssets._();

  // Brand identity assets
  static const logo = 'assets/branding/logo.svg';
  static const icon = 'assets/branding/icon.svg';

  // Optional modality illustrations
  static const modalityStrength = 'assets/exercises/modality_strength.svg';
  static const modalityCardio = 'assets/exercises/modality_cardio.svg';
  static const modalityHiit = 'assets/exercises/modality_hiit.svg';
  static const modalityMobility = 'assets/exercises/modality_mobility.svg';
  static const modalityFunctional = 'assets/exercises/modality_functional.svg';
  static const modalityRecovery = 'assets/exercises/modality_recovery.svg';

  static const modalityIllustrations = <String, String>{
    'strength': modalityStrength,
    'cardio': modalityCardio,
    'hiit': modalityHiit,
    'mobility': modalityMobility,
    'functional': modalityFunctional,
    'recovery': modalityRecovery,
  };

  static String modalityIllustrationFor(String modality) {
    return modalityIllustrations[modality] ?? modalityStrength;
  }
}

class IronBrandIcons {
  IronBrandIcons._();

  // Material Symbols names used as default exercise icons.
  static const strength = 'fitness_center';
  static const cardio = 'monitor_heart';
  static const hiit = 'sprint';
  static const mobility = 'self_improvement';
  static const functional = 'sports_gymnastics';
  static const recovery = 'healing';

  static const modalitySymbols = <String, String>{
    'strength': strength,
    'cardio': cardio,
    'hiit': hiit,
    'mobility': mobility,
    'functional': functional,
    'recovery': recovery,
  };

  static String symbolForModality(String modality) {
    return modalitySymbols[modality] ?? strength;
  }
}

class IronBrandColors {
  IronBrandColors._();

  // Primary
  static const primary = Color(0xFFFF6B35);
  static const primaryLight = Color(0xFFFF8F5E);
  static const primaryDark = Color(0xFFE55A25);

  // Dark theme surfaces
  static const background = Color(0xFF121212);
  static const surface = Color(0xFF1E1E1E);
  static const surfaceElevated = Color(0xFF2A2A2A);
  static const surfaceCard = Color(0xFF252525);
  static const border = Color(0xFF333333);

  // Text
  static const textPrimary = Color(0xFFFAFAFA);
  static const textSecondary = Color(0xFFB3B3B3);
  // `PDR.md` NFR-032 pede contraste acima de 4.5:1 (WCAG AA). O #808080 batia
  // 3.6:1 sobre `surfaceElevated` e 3.9:1 sobre `surfaceCard` — ou seja, texto
  // ilegível justamente dentro dos cartões, que é onde ele aparece. #929292
  // sobe para 4.6:1 no pior fundo mantendo o mesmo cinza.
  static const textTertiary = Color(0xFF929292);
  static const textDisabled = Color(0xFF4D4D4D);

  // Status
  static const success = Color(0xFF4CAF50);
  static const warning = Color(0xFFFFC107);
  // Mesma NFR-032: o vermelho do Material batia 3.9:1 sobre `surfaceElevated` e
  // 4.2:1 sobre `surfaceCard`. Ele é usado como cor de texto e de ícone, nunca
  // como preenchimento, então clarear não muda contraste de nada escrito por
  // cima. #F66358 dá 4.7:1 no pior fundo.
  static const error = Color(0xFFF66358);
  static const info = Color(0xFF2196F3);

  // Muscle group colors
  static const chest = Color(0xFFFF6B35);
  static const back = Color(0xFF2196F3);
  static const legs = Color(0xFF4CAF50);
  static const shoulders = Color(0xFF9C27B0);
  static const biceps = Color(0xFFE91E63);
  static const triceps = Color(0xFFFF9800);
  static const core = Color(0xFF607D8B);
  static const cardioMuscle = Color(0xFFF44336);
}
