import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../../features/auth/domain/entities/auth_session.dart';
import '../config/app_env.dart';
import 'brand_assets_manager.dart';
import 'iron_branding.dart';

class RuntimeBranding {

  const RuntimeBranding({
    required this.appName,
    required this.primaryColorHex,
    required this.secondaryColorHex,
    this.logoUrl,
    this.supportUrl,
    this.onboardingMessage,
    this.gymId,
    this.gymName,
    this.gymSlug,
    this.dashboardLogoUrl,
    this.dashboardLogo2xUrl,
    this.faviconUrl,
    this.appLogoUrl,
    this.appLogo2xUrl,
    this.appIcon1024Url,
    this.appIcon192Url,
    this.appIcon512Url,
    this.appAdaptiveBgUrl,
    this.appAdaptiveFgUrl,
    this.brandVersion = 'v1',
    this.cachedAppLogoPath,
    this.cachedAppLogo2xPath,
    this.cachedAppIcon1024Path,
    this.cachedAppIcon192Path,
    this.cachedAppIcon512Path,
    this.cachedAdaptiveBgPath,
    this.cachedAdaptiveFgPath,
    this.cachedDashboardLogoPath,
    this.cachedDashboardLogo2xPath,
    this.cachedFaviconPath,
  });

  factory RuntimeBranding.fallback() {
    return const RuntimeBranding(
      appName: IronBranding.appName,
      primaryColorHex: '#FF6B35',
      secondaryColorHex: '#0B1220',
    );
  }
  final String appName;
  final String primaryColorHex;
  final String secondaryColorHex;
  final String? logoUrl;
  final String? supportUrl;
  final String? onboardingMessage;
  final String? gymId;
  final String? gymName;
  final String? gymSlug;

  // Dashboard assets
  final String? dashboardLogoUrl;
  final String? dashboardLogo2xUrl;
  final String? faviconUrl;

  // App assets
  final String? appLogoUrl;
  final String? appLogo2xUrl;
  final String? appIcon1024Url;
  final String? appIcon192Url;
  final String? appIcon512Url;
  final String? appAdaptiveBgUrl;
  final String? appAdaptiveFgUrl;

  // Versioning
  final String brandVersion;

  // Cached local paths (downloaded per brand_version)
  final String? cachedAppLogoPath;
  final String? cachedAppLogo2xPath;
  final String? cachedAppIcon1024Path;
  final String? cachedAppIcon192Path;
  final String? cachedAppIcon512Path;
  final String? cachedAdaptiveBgPath;
  final String? cachedAdaptiveFgPath;
  final String? cachedDashboardLogoPath;
  final String? cachedDashboardLogo2xPath;
  final String? cachedFaviconPath;

  Color get primaryColor =>
      _parseHexColor(primaryColorHex, IronBrandColors.primary);
  Color get secondaryColor =>
      _parseHexColor(secondaryColorHex, IronBrandColors.primaryLight);

  RuntimeBranding copyWith({
    String? appName,
    String? primaryColorHex,
    String? secondaryColorHex,
    String? logoUrl,
    String? supportUrl,
    String? onboardingMessage,
    String? gymId,
    String? gymName,
    String? gymSlug,
    String? dashboardLogoUrl,
    String? dashboardLogo2xUrl,
    String? faviconUrl,
    String? appLogoUrl,
    String? appLogo2xUrl,
    String? appIcon1024Url,
    String? appIcon192Url,
    String? appIcon512Url,
    String? appAdaptiveBgUrl,
    String? appAdaptiveFgUrl,
    String? brandVersion,
    String? cachedAppLogoPath,
    String? cachedAppLogo2xPath,
    String? cachedAppIcon1024Path,
    String? cachedAppIcon192Path,
    String? cachedAppIcon512Path,
    String? cachedAdaptiveBgPath,
    String? cachedAdaptiveFgPath,
    String? cachedDashboardLogoPath,
    String? cachedDashboardLogo2xPath,
    String? cachedFaviconPath,
  }) {
    return RuntimeBranding(
      appName: appName ?? this.appName,
      primaryColorHex: primaryColorHex ?? this.primaryColorHex,
      secondaryColorHex: secondaryColorHex ?? this.secondaryColorHex,
      logoUrl: logoUrl ?? this.logoUrl,
      supportUrl: supportUrl ?? this.supportUrl,
      onboardingMessage: onboardingMessage ?? this.onboardingMessage,
      gymId: gymId ?? this.gymId,
      gymName: gymName ?? this.gymName,
      gymSlug: gymSlug ?? this.gymSlug,
      dashboardLogoUrl: dashboardLogoUrl ?? this.dashboardLogoUrl,
      dashboardLogo2xUrl: dashboardLogo2xUrl ?? this.dashboardLogo2xUrl,
      faviconUrl: faviconUrl ?? this.faviconUrl,
      appLogoUrl: appLogoUrl ?? this.appLogoUrl,
      appLogo2xUrl: appLogo2xUrl ?? this.appLogo2xUrl,
      appIcon1024Url: appIcon1024Url ?? this.appIcon1024Url,
      appIcon192Url: appIcon192Url ?? this.appIcon192Url,
      appIcon512Url: appIcon512Url ?? this.appIcon512Url,
      appAdaptiveBgUrl: appAdaptiveBgUrl ?? this.appAdaptiveBgUrl,
      appAdaptiveFgUrl: appAdaptiveFgUrl ?? this.appAdaptiveFgUrl,
      brandVersion: brandVersion ?? this.brandVersion,
      cachedAppLogoPath: cachedAppLogoPath ?? this.cachedAppLogoPath,
      cachedAppLogo2xPath: cachedAppLogo2xPath ?? this.cachedAppLogo2xPath,
      cachedAppIcon1024Path: cachedAppIcon1024Path ?? this.cachedAppIcon1024Path,
      cachedAppIcon192Path: cachedAppIcon192Path ?? this.cachedAppIcon192Path,
      cachedAppIcon512Path: cachedAppIcon512Path ?? this.cachedAppIcon512Path,
      cachedAdaptiveBgPath: cachedAdaptiveBgPath ?? this.cachedAdaptiveBgPath,
      cachedAdaptiveFgPath: cachedAdaptiveFgPath ?? this.cachedAdaptiveFgPath,
      cachedDashboardLogoPath:
          cachedDashboardLogoPath ?? this.cachedDashboardLogoPath,
      cachedDashboardLogo2xPath:
          cachedDashboardLogo2xPath ?? this.cachedDashboardLogo2xPath,
      cachedFaviconPath: cachedFaviconPath ?? this.cachedFaviconPath,
    );
  }

  static RuntimeBranding fromApiPayload(Map<String, dynamic> payload) {
    final fallback = RuntimeBranding.fallback();
    final appName = (payload['app_name'] ?? '').toString().trim();
    final primary =
        (payload['primary_color_hex'] ?? '').toString().trim().toUpperCase();
    final secondary =
        (payload['secondary_color_hex'] ?? '').toString().trim().toUpperCase();
    final logo = (payload['logo_url'] ?? '').toString().trim();
    final support = (payload['support_url'] ?? '').toString().trim();
    final onboarding = (payload['onboarding_message'] ?? '').toString().trim();
    // New fields
    final dashboardLogo =
        (payload['dashboard_logo_url'] ?? '').toString().trim();
    final appLogo = (payload['app_logo_url'] ?? '').toString().trim();
    final appIcon1024 = (payload['app_icon_1024_url'] ?? '').toString().trim();
    final brandVersion = (payload['brand_version'] ?? '').toString().trim();

    return RuntimeBranding(
      appName: appName.isEmpty ? fallback.appName : appName,
      primaryColorHex:
          _isHexColor(primary) ? primary : fallback.primaryColorHex,
      secondaryColorHex:
          _isHexColor(secondary) ? secondary : fallback.secondaryColorHex,
      logoUrl: logo.isEmpty ? null : logo,
      supportUrl: support.isEmpty ? null : support,
      onboardingMessage: onboarding.isEmpty ? null : onboarding,
      gymId: (payload['gym_id'] ?? '').toString().trim().isEmpty
          ? null
          : (payload['gym_id'] ?? '').toString().trim(),
      gymName: (payload['gym_name'] ?? '').toString().trim().isEmpty
          ? null
          : (payload['gym_name'] ?? '').toString().trim(),
      gymSlug: (payload['gym_slug'] ?? '').toString().trim().isEmpty
          ? null
          : (payload['gym_slug'] ?? '').toString().trim(),
      // New
      dashboardLogoUrl: dashboardLogo.isEmpty ? null : dashboardLogo,
      dashboardLogo2xUrl:
          (payload['dashboard_logo_2x_url'] ?? '').toString().trim().isEmpty
              ? null
              : (payload['dashboard_logo_2x_url'] ?? '').toString().trim(),
      faviconUrl: (payload['favicon_url'] ?? '').toString().trim().isEmpty
          ? null
          : (payload['favicon_url'] ?? '').toString().trim(),
      appLogoUrl: appLogo.isEmpty ? null : appLogo,
      appLogo2xUrl: (payload['app_logo_2x_url'] ?? '').toString().trim().isEmpty
          ? null
          : (payload['app_logo_2x_url'] ?? '').toString().trim(),
      appIcon1024Url: appIcon1024.isEmpty ? null : appIcon1024,
      appIcon192Url:
          (payload['app_icon_192_url'] ?? '').toString().trim().isEmpty
              ? null
              : (payload['app_icon_192_url'] ?? '').toString().trim(),
      appIcon512Url:
          (payload['app_icon_512_url'] ?? '').toString().trim().isEmpty
              ? null
              : (payload['app_icon_512_url'] ?? '').toString().trim(),
      appAdaptiveBgUrl:
          (payload['app_adaptive_bg_url'] ?? '').toString().trim().isEmpty
              ? null
              : (payload['app_adaptive_bg_url'] ?? '').toString().trim(),
      appAdaptiveFgUrl:
          (payload['app_adaptive_fg_url'] ?? '').toString().trim().isEmpty
              ? null
              : (payload['app_adaptive_fg_url'] ?? '').toString().trim(),
      brandVersion: brandVersion.isEmpty ? 'v1' : brandVersion,
    );
  }
}

class RuntimeBrandingNotifier extends StateNotifier<RuntimeBranding> {
  RuntimeBrandingNotifier() : super(RuntimeBranding.fallback());

  Future<void> load(AuthSession? session) async {
    final token = session?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      state = RuntimeBranding.fallback();
      return;
    }

    try {
      final uri = _buildUri(baseUrl, '/branding/current');
      final response = await http.get(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
      if (response.statusCode != 200) {
        return;
      }
      final decoded = jsonDecode(response.body);
      final payload = _extractMap(decoded);
      if (payload == null) return;
      final remoteBranding = RuntimeBranding.fromApiPayload(payload);

      final assets = await BrandAssetsManager.instance.sync(
        brandVersion: remoteBranding.brandVersion,
        appLogoUrl: remoteBranding.appLogoUrl,
        appLogo2xUrl: remoteBranding.appLogo2xUrl,
        appIcon1024Url: remoteBranding.appIcon1024Url,
        appIcon192Url: remoteBranding.appIcon192Url,
        appIcon512Url: remoteBranding.appIcon512Url,
        appAdaptiveBgUrl: remoteBranding.appAdaptiveBgUrl,
        appAdaptiveFgUrl: remoteBranding.appAdaptiveFgUrl,
        dashboardLogoUrl: remoteBranding.dashboardLogoUrl,
        dashboardLogo2xUrl: remoteBranding.dashboardLogo2xUrl,
        faviconUrl: remoteBranding.faviconUrl,
      );

      state = remoteBranding.copyWith(
        cachedAppLogoPath: assets.appLogoPath,
        cachedAppLogo2xPath: assets.appLogo2xPath,
        cachedAppIcon1024Path: assets.appIcon1024Path,
        cachedAppIcon192Path: assets.appIcon192Path,
        cachedAppIcon512Path: assets.appIcon512Path,
        cachedAdaptiveBgPath: assets.appAdaptiveBgPath,
        cachedAdaptiveFgPath: assets.appAdaptiveFgPath,
        cachedDashboardLogoPath: assets.dashboardLogoPath,
        cachedDashboardLogo2xPath: assets.dashboardLogo2xPath,
        cachedFaviconPath: assets.faviconPath,
      );
    } catch (_) {
      // Keep current state as fallback; do not crash app startup.
    }
  }

  static Uri _buildUri(String baseUrl, String path) {
    var normalized = baseUrl;
    if (normalized.endsWith('/')) {
      normalized = normalized.substring(0, normalized.length - 1);
    }
    final fullPath = normalized.endsWith('/api/v1')
        ? '$normalized$path'
        : '$normalized/api/v1$path';
    return Uri.parse(fullPath);
  }

  static Map<String, dynamic>? _extractMap(dynamic decoded) {
    if (decoded is Map<String, dynamic>) {
      final wrapped = decoded['data'];
      if (wrapped is Map<String, dynamic>) {
        return wrapped;
      }
      return decoded;
    }
    if (decoded is Map) {
      return decoded.cast<String, dynamic>();
    }
    return null;
  }
}

Color _parseHexColor(String raw, Color fallback) {
  final value = raw.trim().toUpperCase();
  if (!_isHexColor(value)) {
    return fallback;
  }
  final hex = value.substring(1);
  return Color(int.parse('FF$hex', radix: 16));
}

bool _isHexColor(String value) {
  return RegExp(r'^#[0-9A-F]{6}$').hasMatch(value);
}
