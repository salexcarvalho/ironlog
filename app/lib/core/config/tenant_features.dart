/// Feature flags controlled per tenant mode.
class TenantFeatures {

  const TenantFeatures({
    required this.showAcademySelector,
    required this.showGlobalRanking,
    required this.showGlobalChallenges,
  });
  final bool showAcademySelector;
  final bool showGlobalRanking;
  final bool showGlobalChallenges;

  static const central = TenantFeatures(
    showAcademySelector: true,
    showGlobalRanking: true,
    showGlobalChallenges: true,
  );

  static const whitelabel = TenantFeatures(
    showAcademySelector: false,
    showGlobalRanking: false,
    showGlobalChallenges: false,
  );
}
