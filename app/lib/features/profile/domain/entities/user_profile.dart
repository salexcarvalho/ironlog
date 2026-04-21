/// Pure domain entity — a user profile.
/// No dependencies on Flutter, Drift, or JSON.
class UserProfile {
  final String id;
  final String name;
  final String? email;
  final String? avatarUrl;
  final int weeklyGoal;
  final int yearlyGoal;
  final double? bodyWeightKg;
  final String unitSystem;
  final bool isPremium;
  final bool hasAcceptedDisclaimer;
  final bool hasSeenOnboarding;
  final DateTime createdAt;
  final DateTime updatedAt;

  const UserProfile({
    required this.id,
    required this.name,
    this.email,
    this.avatarUrl,
    this.weeklyGoal = 4,
    this.yearlyGoal = 0,
    this.bodyWeightKg,
    this.unitSystem = 'kg',
    this.isPremium = false,
    this.hasAcceptedDisclaimer = false,
    this.hasSeenOnboarding = false,
    required this.createdAt,
    required this.updatedAt,
  });

  UserProfile copyWith({
    String? id,
    String? name,
    String? email,
    String? avatarUrl,
    int? weeklyGoal,
    int? yearlyGoal,
    double? bodyWeightKg,
    String? unitSystem,
    bool? isPremium,
    bool? hasAcceptedDisclaimer,
    bool? hasSeenOnboarding,
    DateTime? createdAt,
    DateTime? updatedAt,
  }) {
    return UserProfile(
      id: id ?? this.id,
      name: name ?? this.name,
      email: email ?? this.email,
      avatarUrl: avatarUrl ?? this.avatarUrl,
      weeklyGoal: weeklyGoal ?? this.weeklyGoal,
      yearlyGoal: yearlyGoal ?? this.yearlyGoal,
      bodyWeightKg: bodyWeightKg ?? this.bodyWeightKg,
      unitSystem: unitSystem ?? this.unitSystem,
      isPremium: isPremium ?? this.isPremium,
      hasAcceptedDisclaimer:
          hasAcceptedDisclaimer ?? this.hasAcceptedDisclaimer,
      hasSeenOnboarding: hasSeenOnboarding ?? this.hasSeenOnboarding,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
    );
  }
}
