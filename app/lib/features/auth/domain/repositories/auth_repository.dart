import 'package:dartz/dartz.dart';

import '../../../../core/errors/failures.dart';
import '../entities/auth_session.dart';

abstract class AuthRepository {
  Future<Either<Failure, AuthSession>> registerWithEmail({
    required String name,
    required String email,
    required String password,
    String? deviceId,
  });

  Future<Either<Failure, AuthSession>> loginWithEmail({
    required String email,
    required String password,
    String? deviceId,
  });

  Future<Either<Failure, AuthSession>> loginWithSocial({
    required AuthProvider provider,
    required String providerUserId,
    String? email,
    String? name,
    String? avatarUrl,
    String? idToken,
    String? deviceId,
  });

  Future<Either<Failure, AuthTokens>> refreshSession({
    required String refreshToken,
  });
}
