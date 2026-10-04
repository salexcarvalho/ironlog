import 'package:dartz/dartz.dart';

import '../../../../core/errors/failures.dart';
import '../../domain/repositories/premium_repository.dart';
import 'premium_repository_impl.dart';

/// Premium via RevenueCat.
///
/// O SDK nativo ainda não está no `pubspec.yaml`, então esta classe mantém o
/// contrato e o estado da entitlement, e as operações de loja devolvem falha
/// em vez de fingir sucesso. A troca para o SDK real acontece dentro de
/// [initialize], [purchase] e [restore], sem tocar em quem consome o
/// repositório.
///
/// O gate já funciona: [isFeatureAvailable] nega os recursos pagos enquanto a
/// entitlement estiver inativa. Falhar fechado é o comportamento correto aqui —
/// liberar por engano custa receita, negar por engano custa um toque no botão
/// de restaurar.
class PremiumRepositoryRevenueCat implements PremiumRepository {
  PremiumRepositoryRevenueCat();

  PremiumStatus _status = const PremiumStatus();
  bool _initialized = false;

  /// Configura o SDK. Chamado pelo provider quando há chave de API.
  Future<void> initialize(String apiKey) async {
    if (apiKey.trim().isEmpty) return;
    _initialized = true;
    // TODO(premium): trocar por Purchases.configure + leitura da entitlement
    // quando o pacote purchases_flutter entrar no pubspec.
  }

  bool get isInitialized => _initialized;

  @override
  Future<PremiumStatus> getStatus() async => _status;

  @override
  Future<List<SubscriptionProduct>> getProducts() async => SubscriptionProduct.all;

  @override
  Future<Either<Failure, PremiumStatus>> purchase(String productId) async {
    if (!_initialized) {
      return const Left(ValidationFailure(
        'RevenueCat não foi inicializado. Informe REVENUECAT_API_KEY na build.',
      ));
    }
    return const Left(ValidationFailure(
      'A integração de compra com o RevenueCat ainda não foi habilitada nesta build.',
    ));
  }

  @override
  Future<Either<Failure, PremiumStatus>> restore() async {
    if (!_initialized) {
      return const Left(ValidationFailure(
        'RevenueCat não foi inicializado. Informe REVENUECAT_API_KEY na build.',
      ));
    }
    return const Left(ValidationFailure(
      'A restauração pelo RevenueCat ainda não foi habilitada nesta build.',
    ));
  }

  @override
  bool isFeatureAvailable(String featureCode) {
    if (_status.isActive) return true;
    // Códigos desconhecidos seguem liberados: um recurso novo só vira pago
    // quando entra explicitamente na tabela.
    return !premiumFeatureCodes.contains(featureCode);
  }

  /// Aplica um status vindo do backend (webhook do RevenueCat via nossa API).
  void applyStatus(PremiumStatus status) {
    _status = status;
  }
}
