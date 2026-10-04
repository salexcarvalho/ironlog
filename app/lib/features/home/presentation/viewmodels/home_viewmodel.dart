import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:freezed_annotation/freezed_annotation.dart';
import 'package:http/http.dart' as http;

import '../../../../core/config/app_env.dart';
import '../../../../shared/di/providers.dart';
import '../../../gamification/domain/entities/gamification.dart';
import '../../../gamification/domain/repositories/gamification_repository.dart';
import '../../../profile/domain/repositories/user_profile_repository.dart';
import '../../../workouts/domain/entities/workout_template.dart';
import '../../../workouts/domain/repositories/workout_session_repository.dart';
import '../../../workouts/domain/repositories/workout_template_repository.dart';

part 'home_viewmodel.freezed.dart';

@freezed
class HomeState with _$HomeState {
  const factory HomeState.initial() = _HomeInitial;
  const factory HomeState.loading() = _HomeLoading;
  const factory HomeState.loaded({
    required String userName,
    required String gymName, // White Label ID
    required String? logoUrl, // White Label Logo
    required int currentStreak,
    required int longestStreak,
    required int level,
    required String levelTitle,
    required int xp,
    required int xpToNextLevel,
    required int weeklyGoal,
    required int weeklyProgress,
    required int totalWorkouts,
    required double totalVolumeKg,
    required List<Achievement> recentAchievements,
    required List<WorkoutTemplate> recentTemplates,
  }) = _HomeLoaded;
  const factory HomeState.error(String message) = _HomeError;
}

class HomeViewModel extends StateNotifier<HomeState> {

  HomeViewModel(
    this._gamificationRepository,
    this._userProfileRepository,
    this._workoutTemplateRepository,
    this._workoutSessionRepository,
    this._apiBaseUrl,
    this._accessToken,
  ) : super(const HomeState.initial());
  final GamificationRepository _gamificationRepository;
  final UserProfileRepository _userProfileRepository;
  final WorkoutTemplateRepository _workoutTemplateRepository;
  final WorkoutSessionRepository _workoutSessionRepository;
  // Temporary dependencies for WhiteLabel
  final String _apiBaseUrl;
  final String? _accessToken;

  Future<void> load() async {
    state = const HomeState.loading();
    try {
      final streak = await _gamificationRepository.getStreak();
      final userLevel = await _gamificationRepository.getUserLevel();
      final stats = await _gamificationRepository.getUserStats();
      final achievements = await _gamificationRepository.getAllAchievements();
      final profile = await _userProfileRepository.getProfile();
      final templates = await _workoutTemplateRepository.getTemplates();
      final weeklySessions = await _workoutSessionRepository.getHistory(
        from: DateTime.now().subtract(const Duration(days: 7)),
      );

      // Attempt to load branding (safe fallback if absent)
      String gymName = 'Sua Academia';
      String? logoUrl;
      try {
        if (_accessToken != null && _accessToken.isNotEmpty) {
          final brandingUri = Uri.parse(_apiBaseUrl.endsWith('/api/v1')
              ? '$_apiBaseUrl/branding/current'
              : '$_apiBaseUrl/api/v1/branding/current');

          final brandingResp =
              await __tryFetchBranding(brandingUri, _accessToken);
          if (brandingResp != null) {
            gymName = (brandingResp['app_name'] ??
                    brandingResp['gym_name'] ??
                    'Sua Academia')
                .toString();
            logoUrl = brandingResp['logo_url']?.toString();
          }
        }
      } catch (_) {
        // Silently ignore if white-label fetch fails, use default
      }

      state = HomeState.loaded(
        userName: profile?.name ?? 'Usuário',
        gymName: gymName,
        logoUrl: logoUrl,
        currentStreak: streak.currentStreak,
        longestStreak: streak.longestStreak,
        level: userLevel.level,
        levelTitle: _getTitle(userLevel.level),
        xp: userLevel.xp,
        xpToNextLevel: userLevel.xpToNextLevel,
        weeklyGoal: profile?.weeklyGoal ?? 4,
        weeklyProgress: weeklySessions.length,
        totalWorkouts: stats.totalWorkouts,
        totalVolumeKg: stats.totalVolumeKg,
        recentAchievements: achievements.where((a) => a.isUnlocked).take(3).toList(),
        recentTemplates: templates.take(20).toList(), // Limit to 20 on home screen
      );
    } catch (e) {
      state = HomeState.error('Erro ao carregar dados: $e');
    }
  }
  
  Future<Map<String, dynamic>?> __tryFetchBranding(
      Uri uri, String token) async {
    try {
      final response = await http.get(uri, headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      }).timeout(const Duration(seconds: 4)); // Fail fast so dashboard loads quick
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body);
        return _extractMap(decoded);
      }
    } catch (_) {
      // Ignore error, return null to use default UI
    }
    return null;
  }

  Map<String, dynamic>? _extractMap(dynamic decoded) {
    if (decoded is Map<String, dynamic>) {
      final wrapped = decoded['data'];
      if (wrapped is Map<String, dynamic>) {
        return wrapped;
      }
      return decoded;
    }
    if (decoded is Map) {
      return decoded.cast<String, dynamic>();
    }
    return null;
  }

  String _getTitle(int level) {
    if (level <= 5) return 'Iniciante';
    if (level <= 10) return 'Soldado de Ferro';
    if (level <= 20) return 'Guerreiro de Ferro';
    if (level <= 30) return 'Cavaleiro de Ferro';
    return 'Lenda de Ferro';
  }
}

final homeViewModelProvider =
    StateNotifierProvider<HomeViewModel, HomeState>((ref) {
  final gamificationRepo = ref.watch(gamificationRepositoryProvider);
  final userProfileRepo = ref.watch(userProfileRepositoryProvider);
  final workoutTemplateRepo = ref.watch(workoutTemplateRepositoryProvider);
  final workoutSessionRepo = ref.watch(workoutSessionRepositoryProvider);
  
  // Try to get token & baseUrl from env/auth logic (basic fallback integration)
  final String apiBaseUrl = AppEnv.apiBaseUrl.trim();
  final String? accessToken = ref.read(authSessionProvider)?.tokens.accessToken;

  return HomeViewModel(
      gamificationRepo, 
      userProfileRepo, 
      workoutTemplateRepo,
      workoutSessionRepo,
      apiBaseUrl,
      accessToken
  );
});
