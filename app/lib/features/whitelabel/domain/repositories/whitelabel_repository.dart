import 'package:dartz/dartz.dart';

import '../../../../core/errors/failures.dart';
import '../entities/gym_branding.dart';

/// Contrato da configuração white-label da academia do usuário.
///
/// `whitelabel` era, junto com `marketplace`, a única feature sem `domain/` e
/// `data/` — `APP_PLAN.md` §5.1 define
/// Presentation → Domain → Data → Infrastructure.
abstract class WhitelabelRepository {
  Future<Either<Failure, GymBranding?>> getMyConfig();

  Future<Either<Failure, GymBranding>> upsertMyConfig(Map<String, dynamic> payload);
}
