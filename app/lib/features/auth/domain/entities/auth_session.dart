enum AuthProvider {
  password,
  google,
  apple,
  facebook,
}

AuthProvider authProviderFromKey(String key) {
  switch (key) {
    case 'google':
      return AuthProvider.google;
    case 'apple':
      return AuthProvider.apple;
    case 'facebook':
      return AuthProvider.facebook;
    case 'password':
    default:
      return AuthProvider.password;
  }
}

String authProviderKey(AuthProvider provider) {
  switch (provider) {
    case AuthProvider.google:
      return 'google';
    case AuthProvider.apple:
      return 'apple';
    case AuthProvider.facebook:
      return 'facebook';
    case AuthProvider.password:
      return 'password';
  }
}

class AuthUser {

  const AuthUser({
    required this.id,
    required this.name,
    required this.email,
    this.avatarUrl,
    this.weeklyGoal = 4,
    this.unitSystem = 'kg',
    this.isPremium = false,
    this.yearlyGoal = 0,
    this.bodyWeightKg,
    this.role = 'member',
  });
  final String id;
  final String name;
  final String email;
  final String? avatarUrl;
  final int weeklyGoal;
  final String unitSystem;
  final bool isPremium;
  final int yearlyGoal;
  final double? bodyWeightKg;
  final String role;

  bool get canAccessWhitelabel =>
      role == 'owner' || role == 'manager' || role == 'superuser';
}

class AuthTokens {

  const AuthTokens({
    required this.accessToken,
    required this.refreshToken,
    required this.expiresIn,
    required this.issuedAt,
  });
  final String accessToken;
  final String refreshToken;
  final int expiresIn;
  final DateTime issuedAt;

  DateTime get expiresAt => issuedAt.add(Duration(seconds: expiresIn));
}

class AuthSession {

  const AuthSession({
    required this.user,
    required this.tokens,
    required this.provider,
  });
  final AuthUser user;
  final AuthTokens tokens;
  final AuthProvider provider;
}
