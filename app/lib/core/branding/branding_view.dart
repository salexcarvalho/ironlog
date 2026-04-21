import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import 'iron_branding.dart';
import 'runtime_branding.dart';

class BrandingView {
  BrandingView._();

  static String resolveAppName(RuntimeBranding branding) {
    final name = branding.appName.trim();
    return name.isEmpty ? IronBranding.appName : name;
  }

  static String resolveAppSlug(RuntimeBranding branding) {
    final name = resolveAppName(branding);
    return _slugify(name, fallback: IronBranding.appSlug);
  }

  static Widget logo({
    required RuntimeBranding branding,
    double width = 140,
    double height = 48,
    BoxFit fit = BoxFit.contain,
    BorderRadius? borderRadius,
  }) {
    final cachedPath = branding.cachedAppLogoPath ??
        branding.cachedDashboardLogoPath;
    final remoteUrl = (branding.appLogoUrl?.trim().isNotEmpty ?? false)
        ? branding.appLogoUrl
        : branding.logoUrl;

    final cachedFile = () {
      final path = cachedPath;
      if (path == null || path.isEmpty) return null;
      final file = File(path);
      return file.existsSync() ? file : null;
    }();

    if (cachedFile != null) {
      return _wrap(
        Image.file(cachedFile, fit: fit),
        width,
        height,
        borderRadius,
      );
    }

    if (remoteUrl != null && remoteUrl.isNotEmpty) {
      return _wrap(
        Image.network(
          remoteUrl,
          fit: fit,
          errorBuilder: (_, __, ___) => SvgPicture.asset(
            IronBrandAssets.logo,
            fit: fit,
          ),
        ),
        width,
        height,
        borderRadius,
      );
    }

    return _wrap(
      SvgPicture.asset(IronBrandAssets.logo, fit: fit),
      width,
      height,
      borderRadius,
    );
  }

  static Widget _wrap(
    Widget child,
    double width,
    double height,
    BorderRadius? borderRadius,
  ) {
    if (borderRadius == null) {
      return SizedBox(width: width, height: height, child: child);
    }
    return SizedBox(
      width: width,
      height: height,
      child: ClipRRect(borderRadius: borderRadius, child: child),
    );
  }

  static String _slugify(String value, {required String fallback}) {
    final trimmed = value.trim().toLowerCase();
    if (trimmed.isEmpty) return fallback;
    final slug = trimmed
        .replaceAll(RegExp(r'[^a-z0-9]+'), '_')
        .replaceAll(RegExp(r'^_+'), '')
        .replaceAll(RegExp(r'_+$'), '');
    return slug.isEmpty ? fallback : slug;
  }
}
