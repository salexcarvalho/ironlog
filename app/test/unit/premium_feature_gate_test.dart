import 'package:flutter_test/flutter_test.dart';

import '../../lib/features/premium/data/repositories/premium_repository_impl.dart';
import '../../lib/features/premium/data/repositories/premium_repository_revenuecat.dart';
import '../../lib/features/premium/domain/repositories/premium_repository.dart';

void main() {
  group('PremiumFeatureCodes', () {
    test('RevenueCat gate blocks AI features when entitlement is inactive', () {
      final repo = PremiumRepositoryRevenueCat();

      expect(repo.isFeatureAvailable(PremiumFeatureCodes.aiCoach), isFalse);
      expect(repo.isFeatureAvailable(PremiumFeatureCodes.aiWorkoutPlan), isFalse);
    });

    test('RevenueCat gate keeps unknown features enabled by default', () {
      final repo = PremiumRepositoryRevenueCat();

      expect(repo.isFeatureAvailable('basic_logging'), isTrue);
    });

    test('Stub repository allows features in debug mode', () {
      final repo = PremiumRepositoryStub();

      expect(repo.isFeatureAvailable(PremiumFeatureCodes.aiCoach), isTrue);
      expect(repo.isFeatureAvailable(PremiumFeatureCodes.aiWorkoutPlan), isTrue);
    });
  });
}
