import '../branding/iron_branding.dart';

/// Spacing scale for consistent layout.
class IronSpacing {
  IronSpacing._();

  static const double xs = 4.0;
  static const double sm = 8.0;
  static const double md = 16.0;
  static const double lg = 24.0;
  static const double xl = 32.0;
  static const double xxl = 48.0;
  static const double xxxl = 64.0;
}

/// Color palette.
class IronColors {
  IronColors._();

  // Primary
  static const orange = IronBrandColors.primary;
  static const orangeLight = IronBrandColors.primaryLight;
  static const orangeDark = IronBrandColors.primaryDark;

  // Dark theme surfaces
  static const background = IronBrandColors.background;
  static const surface = IronBrandColors.surface;
  static const surfaceElevated = IronBrandColors.surfaceElevated;
  static const surfaceCard = IronBrandColors.surfaceCard;
  static const border = IronBrandColors.border;

  // Text
  static const textPrimary = IronBrandColors.textPrimary;
  static const textSecondary = IronBrandColors.textSecondary;
  static const textTertiary = IronBrandColors.textTertiary;
  static const textDisabled = IronBrandColors.textDisabled;

  // Status
  static const success = IronBrandColors.success;
  static const warning = IronBrandColors.warning;
  static const error = IronBrandColors.error;
  static const info = IronBrandColors.info;

  // Muscle group colors
  static const chest = IronBrandColors.chest;
  static const back = IronBrandColors.back;
  static const legs = IronBrandColors.legs;
  static const shoulders = IronBrandColors.shoulders;
  static const biceps = IronBrandColors.biceps;
  static const triceps = IronBrandColors.triceps;
  static const core = IronBrandColors.core;
  static const cardio = IronBrandColors.cardioMuscle;
}
