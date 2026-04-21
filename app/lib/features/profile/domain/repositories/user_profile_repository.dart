import 'package:dartz/dartz.dart';

import '../../../../core/errors/failures.dart';
import '../entities/user_profile.dart';

/// Repository interface for user profile operations.
abstract class UserProfileRepository {
  Future<UserProfile?> getProfile();
  Future<Either<Failure, UserProfile>> createProfile({
    required String name,
    required int weeklyGoal,
    required String unitSystem,
    double? bodyWeightKg,
  });
  Future<Either<Failure, UserProfile>> updateProfile({
    String? name,
    int? weeklyGoal,
    int? yearlyGoal,
    double? bodyWeightKg,
    String? unitSystem,
    String? email,
    String? avatarUrl,
    bool? isPremium,
  });
  Future<bool> hasProfile();
  Future<Either<Failure, void>> acceptDisclaimer();
  Future<Either<Failure, void>> completeOnboarding();
}
