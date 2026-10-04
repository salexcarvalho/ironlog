import 'package:flutter/widgets.dart';

class AppI18n {

  const AppI18n(this.locale);
  final Locale locale;

  static const supportedLocales = [
    Locale('pt'),
    Locale('en'),
    Locale('es'),
  ];

  static const LocalizationsDelegate<AppI18n> delegate = _AppI18nDelegate();

  static AppI18n of(BuildContext context) {
    final result = Localizations.of<AppI18n>(context, AppI18n);
    if (result == null) return const AppI18n(Locale('pt'));
    return result;
  }

  String t(String key) {
    final lang = locale.languageCode.toLowerCase();
    return _localized[lang]?[key] ?? _localized['pt']?[key] ?? key;
  }
}

class _AppI18nDelegate extends LocalizationsDelegate<AppI18n> {
  const _AppI18nDelegate();

  @override
  bool isSupported(Locale locale) => AppI18n.supportedLocales
      .any((l) => l.languageCode == locale.languageCode);

  @override
  Future<AppI18n> load(Locale locale) async => AppI18n(locale);

  @override
  bool shouldReload(covariant LocalizationsDelegate<AppI18n> old) => false;
}

const Map<String, Map<String, String>> _localized = {
  'pt': {
    'community_title': 'Comunidade',
    'community_feed_title': 'Feed de treinos',
    'community_templates_title': 'Templates populares',
    'community_empty_feed_title': 'Nenhum treino compartilhado ainda',
    'community_empty_feed_subtitle':
        'Quando alguém compartilhar, ele aparece aqui.',
    'community_empty_templates_title': 'Nenhum template publicado',
    'community_empty_templates_subtitle':
        'Templates da comunidade aparecerão nesta seção.',
    'common_try_again': 'Tentar novamente',
    'referrals_title': 'Indique e Ganhe Premium',
    'referrals_my_code': 'Seu código',
    'referrals_copy_code': 'Copiar código',
    'referrals_redeem_title': 'Resgatar convite',
    'referrals_redeem_label': 'Código de indicação',
    'referrals_redeem_hint': 'IRONXXXXXX',
    'referrals_redeem_button': 'Resgatar',
    'referrals_redeeming_button': 'Resgatando...',
    'referrals_stats_referrals': 'Indicações',
    'referrals_stats_days': 'Dias ganhos',
    'referrals_login_required':
        'Você precisa estar logado para usar indicações.',
    'referrals_load_failed': 'Falha ao carregar programa de indicações.',
    'referrals_login_to_redeem': 'Faça login para resgatar um código.',
    'referrals_copy_success': 'Código copiado.',
    'referrals_redeem_success': 'Código resgatado com sucesso.',
    'profile_language_title': 'Idioma',
    'profile_language_subtitle': 'Português, English, Español',
    'language_pt': 'Português',
    'language_en': 'English',
    'language_es': 'Español',
    'health_title': 'Apple Health / Google Fit',
    'health_profile_subtitle': 'Conecte e sincronize passos e calorias',
    'health_error_title': 'Falha na integração',
    'health_status_title': 'Status da conexão',
    'health_status_connected': 'Conectado',
    'health_status_not_connected': 'Não conectado',
    'health_connect_button': 'Conectar',
    'health_sync_now_button': 'Sincronizar agora',
    'health_source_label': 'Plataforma',
    'health_today_title': 'Resumo de hoje',
    'health_steps_label': 'Passos',
    'health_calories_label': 'Energia ativa',
    'health_no_data_today': 'Sem dados sincronizados hoje.',
    'health_last_sync_label': 'Última sincronização',
    'health_recent_title': 'Últimos 7 dias',
    'health_recent_empty': 'Sem histórico de sincronização.',
    'health_connect_install_required':
        'Health Connect não disponível. Instale e tente novamente.',
    'health_connect_success': 'Conta de saúde conectada com sucesso.',
    'health_connect_error': 'Não foi possível conectar a conta de saúde.',
    'health_sync_success': 'Sincronização concluída.',
    'health_sync_error': 'Falha ao sincronizar dados de saúde.',
    'health_platform_ios': 'Apple Health',
    'health_platform_android': 'Google Fit / Health Connect',
  },
  'en': {
    'community_title': 'Community',
    'community_feed_title': 'Workout feed',
    'community_templates_title': 'Popular templates',
    'community_empty_feed_title': 'No shared workouts yet',
    'community_empty_feed_subtitle': 'Shared workouts will appear here.',
    'community_empty_templates_title': 'No published templates',
    'community_empty_templates_subtitle':
        'Community templates will appear in this section.',
    'common_try_again': 'Try again',
    'referrals_title': 'Invite and Earn Premium',
    'referrals_my_code': 'Your code',
    'referrals_copy_code': 'Copy code',
    'referrals_redeem_title': 'Redeem invite',
    'referrals_redeem_label': 'Referral code',
    'referrals_redeem_hint': 'IRONXXXXXX',
    'referrals_redeem_button': 'Redeem',
    'referrals_redeeming_button': 'Redeeming...',
    'referrals_stats_referrals': 'Referrals',
    'referrals_stats_days': 'Days earned',
    'referrals_login_required': 'You must be logged in to use referrals.',
    'referrals_load_failed': 'Failed to load referral program.',
    'referrals_login_to_redeem': 'Log in to redeem a code.',
    'referrals_copy_success': 'Code copied.',
    'referrals_redeem_success': 'Code redeemed successfully.',
    'profile_language_title': 'Language',
    'profile_language_subtitle': 'Português, English, Español',
    'language_pt': 'Português',
    'language_en': 'English',
    'language_es': 'Español',
    'health_title': 'Apple Health / Google Fit',
    'health_profile_subtitle': 'Connect and sync steps and calories',
    'health_error_title': 'Integration failed',
    'health_status_title': 'Connection status',
    'health_status_connected': 'Connected',
    'health_status_not_connected': 'Not connected',
    'health_connect_button': 'Connect',
    'health_sync_now_button': 'Sync now',
    'health_source_label': 'Platform',
    'health_today_title': 'Today summary',
    'health_steps_label': 'Steps',
    'health_calories_label': 'Active energy',
    'health_no_data_today': 'No data synced today.',
    'health_last_sync_label': 'Last sync',
    'health_recent_title': 'Last 7 days',
    'health_recent_empty': 'No sync history yet.',
    'health_connect_install_required':
        'Health Connect is not available. Install it and try again.',
    'health_connect_success': 'Health account connected successfully.',
    'health_connect_error': 'Could not connect health account.',
    'health_sync_success': 'Sync completed.',
    'health_sync_error': 'Failed to sync health data.',
    'health_platform_ios': 'Apple Health',
    'health_platform_android': 'Google Fit / Health Connect',
  },
  'es': {
    'community_title': 'Comunidad',
    'community_feed_title': 'Feed de entrenamientos',
    'community_templates_title': 'Plantillas populares',
    'community_empty_feed_title': 'Aún no hay entrenamientos compartidos',
    'community_empty_feed_subtitle':
        'Los entrenamientos compartidos aparecerán aquí.',
    'community_empty_templates_title': 'No hay plantillas publicadas',
    'community_empty_templates_subtitle':
        'Las plantillas de la comunidad aparecerán en esta sección.',
    'common_try_again': 'Intentar de nuevo',
    'referrals_title': 'Invita y Gana Premium',
    'referrals_my_code': 'Tu código',
    'referrals_copy_code': 'Copiar código',
    'referrals_redeem_title': 'Canjear invitación',
    'referrals_redeem_label': 'Código de referido',
    'referrals_redeem_hint': 'IRONXXXXXX',
    'referrals_redeem_button': 'Canjear',
    'referrals_redeeming_button': 'Canjeando...',
    'referrals_stats_referrals': 'Referidos',
    'referrals_stats_days': 'Días ganados',
    'referrals_login_required': 'Debes iniciar sesión para usar referidos.',
    'referrals_load_failed': 'No se pudo cargar el programa de referidos.',
    'referrals_login_to_redeem': 'Inicia sesión para canjear un código.',
    'referrals_copy_success': 'Código copiado.',
    'referrals_redeem_success': 'Código canjeado con éxito.',
    'profile_language_title': 'Idioma',
    'profile_language_subtitle': 'Português, English, Español',
    'language_pt': 'Português',
    'language_en': 'English',
    'language_es': 'Español',
    'health_title': 'Apple Health / Google Fit',
    'health_profile_subtitle': 'Conecta y sincroniza pasos y calorías',
    'health_error_title': 'Error de integración',
    'health_status_title': 'Estado de conexión',
    'health_status_connected': 'Conectado',
    'health_status_not_connected': 'No conectado',
    'health_connect_button': 'Conectar',
    'health_sync_now_button': 'Sincronizar ahora',
    'health_source_label': 'Plataforma',
    'health_today_title': 'Resumen de hoy',
    'health_steps_label': 'Pasos',
    'health_calories_label': 'Energía activa',
    'health_no_data_today': 'Sin datos sincronizados hoy.',
    'health_last_sync_label': 'Última sincronización',
    'health_recent_title': 'Últimos 7 días',
    'health_recent_empty': 'Sin historial de sincronización.',
    'health_connect_install_required':
        'Health Connect no está disponible. Instálalo e inténtalo de nuevo.',
    'health_connect_success': 'Cuenta de salud conectada con éxito.',
    'health_connect_error': 'No se pudo conectar la cuenta de salud.',
    'health_sync_success': 'Sincronización completada.',
    'health_sync_error': 'Error al sincronizar datos de salud.',
    'health_platform_ios': 'Apple Health',
    'health_platform_android': 'Google Fit / Health Connect',
  },
};
