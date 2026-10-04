/// Base failure class for all domain errors.
abstract class Failure {

  const Failure(this.message);
  final String message;

  @override
  String toString() => '$runtimeType: $message';
}

/// Database operation failed.
class DatabaseFailure extends Failure {
  const DatabaseFailure(super.message);
}

/// Validation failed (invalid input).
class ValidationFailure extends Failure {
  const ValidationFailure(super.message);
}

/// Resource not found.
class NotFoundFailure extends Failure {
  const NotFoundFailure(super.message);
}

/// Premium feature access required.
class PremiumRequiredFailure extends Failure {
  const PremiumRequiredFailure()
      : super('This feature requires a Premium subscription.');
}

/// Limit reached (e.g., template count for free users).
class LimitReachedFailure extends Failure {
  const LimitReachedFailure(super.message);
}

/// Falha ao falar com o servidor — timeout, DNS, sem conexão.
///
/// Separada de [ServerFailure] porque o app é offline-first: sem rede é um
/// estado esperado, que pede "tente de novo", enquanto uma resposta de erro do
/// servidor pede outra ação.
class NetworkFailure extends Failure {
  const NetworkFailure(super.message);
}

/// O servidor respondeu, mas com erro.
class ServerFailure extends Failure {
  const ServerFailure(super.message);
}
