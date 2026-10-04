import 'package:dartz/dartz.dart';
import 'package:flutter/foundation.dart';

import '../../../../core/errors/failures.dart';
import '../../domain/repositories/premium_repository.dart';

/// Implementação de desenvolvimento do premium.
///
/// Em debug libera tudo, para que as telas com gate possam ser abertas sem uma
/// conta de loja configurada. Em release nega — assim um build de produção que
/// esqueceu de ligar o RevenueCat falha fechado, e não distribui premium de
/// graça.
///
/// Compra e restauração sempre falham: não há loja por trás. Chamar essas
/// operações num build de desenvolvimento é engano, e devolver sucesso
/// esconderia o engano até a produção.
class PremiumRepositoryStub implements PremiumRepository {
  const PremiumRepositoryStub();

  static const _developmentUnlock = kDebugMode;

  @override
  Future<PremiumStatus> getStatus() async => const PremiumStatus(
        isPremium: _developmentUnlock,
        productId: _developmentUnlock ? 'debug_unlock' : null,
      );

  @override
  Future<List<SubscriptionProduct>> getProducts() async => SubscriptionProduct.all;

  @override
  Future<Either<Failure, PremiumStatus>> purchase(String productId) async =>
      const Left(ValidationFailure(
        'Compras não estão disponíveis nesta build. '
        'Use --dart-define=USE_REVENUECAT=true com uma chave de API válida.',
      ));

  @override
  Future<Either<Failure, PremiumStatus>> restore() async =>
      const Left(ValidationFailure(
        'Restauração não está disponível nesta build. '
        'Use --dart-define=USE_REVENUECAT=true com uma chave de API válida.',
      ));

  @override
  bool isFeatureAvailable(String featureCode) {
    if (_developmentUnlock) return true;
    // Fora do debug, só o que não é pago segue liberado.
    return !_premiumFeatureCodes.contains(featureCode);
  }
}

/// Códigos que exigem assinatura ativa.
///
/// Um código fora desta lista é tratado como gratuito: recursos novos entram
/// liberados até serem explicitamente marcados como pagos, o que evita que um
/// gate apareça sem ninguém ter decidido por ele.
const Set<String> _premiumFeatureCodes = {
  PremiumFeatureCodes.templatesUnlimited,
  PremiumFeatureCodes.historyUnlimited,
  PremiumFeatureCodes.evolutionUnlimited,
  PremiumFeatureCodes.adsFree,
  PremiumFeatureCodes.exportUnlimited,
  PremiumFeatureCodes.advancedStats,
  PremiumFeatureCodes.cloudBackup,
  PremiumFeatureCodes.oneRmEstimation,
  PremiumFeatureCodes.volumeHeatmap,
  PremiumFeatureCodes.weeklyVolumeBreakdown,
  PremiumFeatureCodes.aiCoach,
  PremiumFeatureCodes.aiWorkoutPlan,
};

/// Exposto para o repositório do RevenueCat aplicar a mesma tabela.
Set<String> get premiumFeatureCodes => _premiumFeatureCodes;
