import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

import '../branding/iron_branding.dart';
import '../branding/runtime_branding.dart';
import 'app_env.dart';
import 'tenant_features.dart';
import 'tenant_mode.dart';

/// Centralized tenant configuration singleton.
///
/// Resolution order:
///   1. --dart-define ACADEMY_SLUG
///   2. assets/config/{slug}.json (bundle)
///   3. GET /branding/public/{slug} (runtime API)
///   4. Fallback → central mode with IronBranding defaults
class TenantConfig {

  const TenantConfig._internal({
    required this.mode,
    this.academyId,
    this.academySlug,
    required this.appName,
    required this.displayName,
    required this.primaryColorHex,
    required this.secondaryColorHex,
    required this.features,
  });
  static TenantConfig? _instance;

  // ── Fields ──────────────────────────────────────────────────

  final TenantMode mode;
  final String? academyId;
  final String? academySlug;
  final String appName;
  final String displayName;
  final String primaryColorHex;
  final String secondaryColorHex;
  final TenantFeatures features;

  static TenantConfig get instance {
    final inst = _instance;
    if (inst == null) {
      throw StateError(
        'TenantConfig.resolve() must be called before accessing instance.',
      );
    }
    return inst;
  }

  static bool get isInitialized => _instance != null;

  bool isWhitelabel() => mode == TenantMode.whitelabel;
  bool isCentral() => mode == TenantMode.central;
  String? getAcademyId() => academyId;
  bool showAcademySelector() => features.showAcademySelector;

  // ── Resolution ──────────────────────────────────────────────

  static Future<TenantConfig> resolve() async {
    if (_instance != null) return _instance!;

    // Step 1: Check dart-define
    const dartSlug = String.fromEnvironment('ACADEMY_SLUG');
    if (dartSlug.isNotEmpty) {
      final config = await _resolveFromDartDefine(dartSlug);
      if (config != null) {
        _instance = config;
        return _instance!;
      }
    }

    // Step 2: Central mode fallback
    _instance = _centralDefault();
    return _instance!;
  }

  static Future<TenantConfig?> _resolveFromDartDefine(String slug) async {
    // Step 2a: Try bundled JSON config
    final bundled = await _loadBundledConfig(slug);
    if (bundled != null) {
      return _fromBundle(bundled);
    }

    // Step 2b: Try remote API
    final remote = await _fetchRemoteConfig(slug);
    if (remote != null) {
      return _fromRemote(remote);
    }

    // Fallback to central mode when a white-label config cannot be resolved.
    return null;
  }

  static TenantConfig _centralDefault() {
    return const TenantConfig._internal(
      mode: TenantMode.central,
      appName: IronBranding.appName,
      displayName: IronBranding.appName,
      primaryColorHex: '#FF6B35',
      secondaryColorHex: '#0B1220',
      features: TenantFeatures.central,
    );
  }

  // ── Bundled config ──────────────────────────────────────────

  static Future<Map<String, dynamic>?> _loadBundledConfig(String slug) async {
    try {
      final content = await rootBundle.loadString('assets/config/$slug.json');
      final map = jsonDecode(content) as Map<String, dynamic>;
      return map;
    } catch (_) {
      return null;
    }
  }

  static TenantConfig _fromBundle(Map<String, dynamic> data) {
    final slug = (data['academy_slug'] as String?)?.trim() ?? '';
    return TenantConfig._internal(
      mode: TenantMode.whitelabel,
      academyId: (data['academy_id'] as String?)?.trim(),
      academySlug: slug.isEmpty ? null : slug,
      appName: (data['app_name'] as String?)?.trim() ?? _slugToName(slug),
      displayName:
          (data['display_name'] as String?)?.trim() ?? _slugToName(slug),
      primaryColorHex: _parseHex(data['primary_color'], '#FF6B35'),
      secondaryColorHex: _parseHex(data['secondary_color'], '#0B1220'),
      features: TenantFeatures.whitelabel,
    );
  }

  // ── Remote config ───────────────────────────────────────────

  static Future<Map<String, dynamic>?> _fetchRemoteConfig(String slug) async {
    try {
      final baseUrl = AppEnv.apiBaseUrl.trim();
      if (baseUrl.isEmpty) return null;

      var normalized = baseUrl;
      if (normalized.endsWith('/')) {
        normalized = normalized.substring(0, normalized.length - 1);
      }
      final uri = Uri.parse('$normalized/api/v1/branding/public/$slug');

      final response = await http.get(
        uri,
        headers: {'Content-Type': 'application/json'},
      ).timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        final data = decoded['data'];
        if (data is Map<String, dynamic>) return data;
        return decoded;
      }
    } catch (_) {
      // Network error — proceed with defaults
    }
    return null;
  }

  static TenantConfig _fromRemote(Map<String, dynamic> data) {
    final slug = (data['gym_slug'] as String?)?.trim() ?? '';
    final fallback = RuntimeBranding.fallback();
    return TenantConfig._internal(
      mode: TenantMode.whitelabel,
      academySlug: slug.isEmpty ? null : slug,
      appName: (data['app_name'] as String?)?.trim() ?? fallback.appName,
      displayName: (data['gym_name'] as String?)?.trim() ?? _slugToName(slug),
      primaryColorHex:
          (data['primary_color_hex'] as String?)?.trim().toUpperCase() ??
              fallback.primaryColorHex,
      secondaryColorHex:
          (data['secondary_color_hex'] as String?)?.trim().toUpperCase() ??
              fallback.secondaryColorHex,
      features: TenantFeatures.whitelabel,
    );
  }

  // ── Helpers ─────────────────────────────────────────────────

  static String _slugToName(String slug) {
    return slug
        .replaceAll('-', ' ')
        .replaceAll('_', ' ')
        .split(' ')
        .map((w) => w.isEmpty ? '' : '${w[0].toUpperCase()}${w.substring(1)}')
        .join(' ');
  }

  static String _parseHex(dynamic value, String fallback) {
    if (value == null) return fallback;
    final str = value.toString().trim().toUpperCase();
    if (RegExp(r'^#[0-9A-F]{6}$').hasMatch(str)) return str;
    return fallback;
  }
}
