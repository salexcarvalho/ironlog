import 'package:dartz/dartz.dart';

import '../../../../core/branding/iron_branding.dart';
import '../../../../core/errors/failures.dart';

/// Canonical feature codes used by premium gates across the app.
class PremiumFeatureCodes {
  PremiumFeatureCodes._();

  static const templatesUnlimited = 'templates_unlimited';
  static const historyUnlimited = 'history_unlimited';
  static const evolutionUnlimited = 'evolution_unlimited';
  static const adsFree = 'ads_free';
  static const exportUnlimited = 'export_unlimited';
  static const advancedStats = 'advanced_stats';
  static const cloudBackup = 'cloud_backup';
  static const oneRmEstimation = 'one_rm_estimation';
  static const volumeHeatmap = 'volume_heatmap';
  static const weeklyVolumeBreakdown = 'weekly_volume_breakdown';
  static const aiCoach = 'ai_coach';
  static const aiWorkoutPlan = 'ai_workout_plan';
}

/// Premium subscription status.
class PremiumStatus {

  const PremiumStatus({
    this.isPremium = false,
    this.expiresAt,
    this.productId,
    this.transactionId,
  });
  final bool isPremium;
  final DateTime? expiresAt;
  final String? productId;
  final String? transactionId;

  bool get isActive =>
      isPremium && (expiresAt == null || expiresAt!.isAfter(DateTime.now()));
}

/// Available subscription products.
class SubscriptionProduct {

  const SubscriptionProduct({
    required this.id,
    required this.title,
    required this.description,
    required this.price,
    required this.period,
    this.isPopular = false,
  });
  final String id;
  final String title;
  final String description;
  final String price;
  final String period;
  final bool isPopular;

  /// Monthly plan.
  static const monthly = SubscriptionProduct(
    id: IronBranding.premiumMonthlyProductId,
    title: 'Mensal',
    description: 'Acesso completo ao ${IronBranding.premiumName}',
    price: 'R\$ 9,90',
    period: 'mês',
  );

  /// Annual plan (33% savings).
  static const annual = SubscriptionProduct(
    id: IronBranding.premiumAnnualProductId,
    title: 'Anual',
    description: 'Economize 33% com o plano anual',
    price: 'R\$ 79,90',
    period: 'ano',
    isPopular: true,
  );

  static const all = [monthly, annual];
}

/// Repository interface for premium/subscription operations.
abstract class PremiumRepository {
  /// Get current premium status.
  Future<PremiumStatus> getStatus();

  /// Get available subscription products.
  Future<List<SubscriptionProduct>> getProducts();

  /// Purchase a subscription.
  Future<Either<Failure, PremiumStatus>> purchase(String productId);

  /// Restore previous purchases.
  Future<Either<Failure, PremiumStatus>> restore();

  /// Check if a feature is available for current subscription level.
  bool isFeatureAvailable(String featureCode);
}
