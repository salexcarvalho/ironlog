import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';

import '../utils/local_storage.dart';

class BrandAssetSnapshot {

  const BrandAssetSnapshot({
    this.appLogoPath,
    this.appLogo2xPath,
    this.appIcon1024Path,
    this.appIcon192Path,
    this.appIcon512Path,
    this.appAdaptiveBgPath,
    this.appAdaptiveFgPath,
    this.dashboardLogoPath,
    this.dashboardLogo2xPath,
    this.faviconPath,
  });
  final String? appLogoPath;
  final String? appLogo2xPath;
  final String? appIcon1024Path;
  final String? appIcon192Path;
  final String? appIcon512Path;
  final String? appAdaptiveBgPath;
  final String? appAdaptiveFgPath;
  final String? dashboardLogoPath;
  final String? dashboardLogo2xPath;
  final String? faviconPath;
}

/// Syncs brand assets locally and keeps only the active brand_version folder.
class BrandAssetsManager {
  BrandAssetsManager._();
  static final BrandAssetsManager instance = BrandAssetsManager._();

  /// Cliente HTTP e raiz do cache, ambos substituíveis em teste.
  ///
  /// As chamadas eram `http.get` estático e `getApplicationSupportDirectory()`
  /// direto, o que deixava este arquivo — 228 linhas que baixam e apagam
  /// arquivos do usuário — impossível de exercitar.
  http.Client _client = http.Client();
  Directory? _rootOverride;

  @visibleForTesting
  void configureForTesting({http.Client? client, Directory? root}) {
    // Cada campo só é trocado quando informado: chamar com um deles não pode
    // zerar o outro. Use `resetForTesting` para limpar os dois.
    if (client != null) _client = client;
    if (root != null) _rootOverride = root;
  }

  @visibleForTesting
  void resetForTesting() {
    _client = http.Client();
    _rootOverride = null;
  }

  static const _versionKey = 'branding_assets_version';
  static const _keyAppLogo = 'branding_asset_app_logo';
  static const _keyAppLogo2x = 'branding_asset_app_logo_2x';
  static const _keyAppIcon1024 = 'branding_asset_app_icon_1024';
  static const _keyAppIcon192 = 'branding_asset_app_icon_192';
  static const _keyAppIcon512 = 'branding_asset_app_icon_512';
  static const _keyAdaptiveBg = 'branding_asset_app_adaptive_bg';
  static const _keyAdaptiveFg = 'branding_asset_app_adaptive_fg';
  static const _keyDashboardLogo = 'branding_asset_dashboard_logo';
  static const _keyDashboardLogo2x = 'branding_asset_dashboard_logo_2x';
  static const _keyFavicon = 'branding_asset_favicon';

  static const _allAssetKeys = <String>[
    _keyAppLogo,
    _keyAppLogo2x,
    _keyAppIcon1024,
    _keyAppIcon192,
    _keyAppIcon512,
    _keyAdaptiveBg,
    _keyAdaptiveFg,
    _keyDashboardLogo,
    _keyDashboardLogo2x,
    _keyFavicon,
  ];

  Future<BrandAssetSnapshot> sync({
    required String brandVersion,
    String? appLogoUrl,
    String? appLogo2xUrl,
    String? appIcon1024Url,
    String? appIcon192Url,
    String? appIcon512Url,
    String? appAdaptiveBgUrl,
    String? appAdaptiveFgUrl,
    String? dashboardLogoUrl,
    String? dashboardLogo2xUrl,
    String? faviconUrl,
  }) async {
    final normalizedVersion = brandVersion.trim();
    if (normalizedVersion.isEmpty) {
      return _readSnapshotFromStorage();
    }

    final currentVersion = LocalStorage.getString(_versionKey)?.trim();
    if (currentVersion == normalizedVersion) {
      return _readSnapshotFromStorage();
    }

    try {
      if (currentVersion != null && currentVersion.isNotEmpty) {
        await _deleteVersionDir(currentVersion);
      }

      final versionDir = await _getVersionDir(normalizedVersion);
      await versionDir.create(recursive: true);

      final downloaded = <String, String?>{
        _keyAppLogo: await _downloadToVersionDir(
          versionDir: versionDir,
          url: appLogoUrl,
          fallbackName: 'app-logo',
        ),
        _keyAppLogo2x: await _downloadToVersionDir(
          versionDir: versionDir,
          url: appLogo2xUrl,
          fallbackName: 'app-logo-2x',
        ),
        _keyAppIcon1024: await _downloadToVersionDir(
          versionDir: versionDir,
          url: appIcon1024Url,
          fallbackName: 'app-icon-1024',
        ),
        _keyAppIcon192: await _downloadToVersionDir(
          versionDir: versionDir,
          url: appIcon192Url,
          fallbackName: 'app-icon-192',
        ),
        _keyAppIcon512: await _downloadToVersionDir(
          versionDir: versionDir,
          url: appIcon512Url,
          fallbackName: 'app-icon-512',
        ),
        _keyAdaptiveBg: await _downloadToVersionDir(
          versionDir: versionDir,
          url: appAdaptiveBgUrl,
          fallbackName: 'adaptive-bg',
        ),
        _keyAdaptiveFg: await _downloadToVersionDir(
          versionDir: versionDir,
          url: appAdaptiveFgUrl,
          fallbackName: 'adaptive-fg',
        ),
        _keyDashboardLogo: await _downloadToVersionDir(
          versionDir: versionDir,
          url: dashboardLogoUrl,
          fallbackName: 'dashboard-logo',
        ),
        _keyDashboardLogo2x: await _downloadToVersionDir(
          versionDir: versionDir,
          url: dashboardLogo2xUrl,
          fallbackName: 'dashboard-logo-2x',
        ),
        _keyFavicon: await _downloadToVersionDir(
          versionDir: versionDir,
          url: faviconUrl,
          fallbackName: 'favicon',
        ),
      };

      await LocalStorage.setString(_versionKey, normalizedVersion);
      for (final key in _allAssetKeys) {
        final value = downloaded[key];
        if (value == null || value.isEmpty) {
          await LocalStorage.remove(key);
        } else {
          await LocalStorage.setString(key, value);
        }
      }
    } catch (_) {
      // Best effort cache. Keep app functional even without local asset sync.
    }

    return _readSnapshotFromStorage();
  }

  BrandAssetSnapshot _readSnapshotFromStorage() {
    return BrandAssetSnapshot(
      appLogoPath: LocalStorage.getString(_keyAppLogo),
      appLogo2xPath: LocalStorage.getString(_keyAppLogo2x),
      appIcon1024Path: LocalStorage.getString(_keyAppIcon1024),
      appIcon192Path: LocalStorage.getString(_keyAppIcon192),
      appIcon512Path: LocalStorage.getString(_keyAppIcon512),
      appAdaptiveBgPath: LocalStorage.getString(_keyAdaptiveBg),
      appAdaptiveFgPath: LocalStorage.getString(_keyAdaptiveFg),
      dashboardLogoPath: LocalStorage.getString(_keyDashboardLogo),
      dashboardLogo2xPath: LocalStorage.getString(_keyDashboardLogo2x),
      faviconPath: LocalStorage.getString(_keyFavicon),
    );
  }

  Future<Directory> _getVersionDir(String version) async {
    final root = _rootOverride ?? await getApplicationSupportDirectory();
    return Directory('${root.path}/branding_assets/$version');
  }

  Future<void> _deleteVersionDir(String version) async {
    final dir = await _getVersionDir(version);
    if (await dir.exists()) {
      await dir.delete(recursive: true);
    }
  }

  Future<String?> _downloadToVersionDir({
    required Directory versionDir,
    required String? url,
    required String fallbackName,
  }) async {
    final source = url?.trim() ?? '';
    if (source.isEmpty) return null;

    try {
      final uri = Uri.parse(source);
      final response = await _client.get(uri).timeout(const Duration(seconds: 8));
      if (response.statusCode < 200 || response.statusCode >= 300) return null;
      if (response.bodyBytes.isEmpty) return null;

      final extension = _resolveExtensionFromUri(uri, response.headers['content-type']);
      final file = File('${versionDir.path}/$fallbackName$extension');
      await file.writeAsBytes(response.bodyBytes, flush: true);
      return file.path;
    } catch (_) {
      return null;
    }
  }

  String _resolveExtensionFromUri(Uri uri, String? contentType) {
    final path = uri.path.toLowerCase();
    if (path.endsWith('.png')) return '.png';
    if (path.endsWith('.jpg') || path.endsWith('.jpeg')) return '.jpg';
    if (path.endsWith('.webp')) return '.webp';
    if (path.endsWith('.svg')) return '.svg';

    final ct = (contentType ?? '').toLowerCase();
    if (ct.contains('png')) return '.png';
    if (ct.contains('jpeg') || ct.contains('jpg')) return '.jpg';
    if (ct.contains('webp')) return '.webp';
    if (ct.contains('svg')) return '.svg';
    return '.bin';
  }
}
