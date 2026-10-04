import 'package:dartz/dartz.dart';

import '../../../../core/errors/failures.dart';
import '../entities/professional.dart';

/// Contrato do marketplace de consultorias.
///
/// A feature não tinha esta camada: as telas chamavam `http.get` direto,
/// pulando domínio e dados — o oposto do que `APP_PLAN.md` §5.1 define e do
/// motivo pelo qual `ARCHITECTURE.md` ADR-004 escolheu Clean Architecture
/// ("Testable, maintainable, scalable"). Não por acaso, eram os arquivos de
/// pior cobertura do app.
abstract class MarketplaceRepository {
  Future<Either<Failure, List<Professional>>> listProfessionals({
    String? query,
    String? specialty,
    int limit,
  });

  Future<Either<Failure, Professional?>> getMyProfile();

  Future<Either<Failure, Professional>> upsertMyProfile(Map<String, dynamic> payload);

  Future<Either<Failure, ReviewPage>> listReviews(
    String professionalId, {
    int page,
    int pageSize,
  });

  Future<Either<Failure, ProfessionalReview>> submitReview(
    String professionalId, {
    required int rating,
    String? comment,
  });
}
