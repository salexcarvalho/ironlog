/// Base failure class for all domain errors.
abstract class Failure {
  final String message;

  const Failure(this.message);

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
