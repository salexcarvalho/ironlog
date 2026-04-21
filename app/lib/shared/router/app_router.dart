import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../features/auth/presentation/screens/login_screen.dart';
import '../../features/community/presentation/screens/community_screen.dart';
import '../../features/consultations/presentation/screens/consultation_chat_screen.dart';
import '../../features/consultations/presentation/screens/consultations_screen.dart';
import '../../features/evolution/presentation/screens/ai_coach_screen.dart';
import '../../features/evolution/presentation/screens/ai_workout_plan_screen.dart';
import '../../features/evolution/presentation/screens/evolution_screen.dart';
import '../../features/history/presentation/screens/history_screen.dart';
import '../../features/home/presentation/screens/home_screen.dart';
import '../../features/marketplace/presentation/screens/marketplace_screen.dart';
import '../../features/marketplace/presentation/screens/professional_dashboard_screen.dart';
import '../../features/onboarding/presentation/screens/intro_screen.dart';
import '../../features/onboarding/presentation/screens/onboarding_screen.dart';
import '../../features/premium/domain/repositories/premium_repository.dart';
import '../../features/premium/presentation/screens/premium_screen.dart';
import '../../features/profile/presentation/screens/health_sync_screen.dart';
import '../../features/profile/presentation/screens/profile_screen.dart';
import '../../features/referrals/presentation/screens/referrals_screen.dart';
import '../../features/whitelabel/presentation/screens/whitelabel_screen.dart';
import '../../features/workouts/presentation/screens/workout_templates_screen.dart';
import '../di/providers.dart';

/// Main app router with bottom navigation shell and onboarding guard.
GoRouter appRouter(WidgetRef ref) {
  return GoRouter(
    initialLocation: '/home',
    redirect: (context, state) {
      final hasSeenIntro = ref.read(hasSeenIntroProvider);
      final hasSeenOnboarding = ref.read(hasSeenOnboardingProvider);
      final authSession = ref.read(authSessionProvider);
      final path = state.uri.path;
      final isGoingToIntro = path == '/intro';
      final isGoingToOnboarding = path == '/onboarding';
      final isGoingToPremium = path == '/premium';
      final isAuthRoute = path == '/login' || path == '/register';
      final isAiRoute = path == '/ai-coach' || path == '/ai-workout-plan';
      final premiumRepo = ref.read(premiumRepositoryProvider);
      final hasAiAccess =
          (authSession?.user.isPremium ?? false) ||
          premiumRepo.isFeatureAvailable(PremiumFeatureCodes.aiCoach) ||
          premiumRepo.isFeatureAvailable(PremiumFeatureCodes.aiWorkoutPlan);

      // 0th: intro gate — show first-launch presentation before anything else
      if (!hasSeenIntro && !isGoingToIntro) {
        return '/intro';
      }

      // 1st: auth gate — must be signed in before anything else
      if (authSession == null && !isAuthRoute && !isGoingToIntro) {
        return '/login';
      }

      // 2nd: onboarding gate — after login, complete profile setup
      if (authSession != null && !hasSeenOnboarding && !isGoingToOnboarding) {
        return '/onboarding';
      }

      // 3rd: premium gate for AI routes
      if (authSession != null &&
          hasSeenOnboarding &&
          isAiRoute &&
          !hasAiAccess &&
          !isGoingToPremium) {
        return '/premium';
      }

      // 3rd: already authenticated + onboarded, leave auth/intro routes
      if (authSession != null && (isAuthRoute || isGoingToIntro)) {
        return '/home';
      }

      return null;
    },
    routes: [
      // ── Intro ──
      GoRoute(
        path: '/intro',
        builder: (context, state) => const IntroScreen(),
      ),
      // ── Onboarding ──
      GoRoute(
        path: '/onboarding',
        builder: (context, state) => const OnboardingScreen(),
      ),
      GoRoute(
        path: '/login',
        builder: (context, state) => const LoginScreen(),
      ),
      GoRoute(
        path: '/register',
        builder: (context, state) => const LoginScreen(isRegisterMode: true),
      ),
      GoRoute(
        path: '/community',
        builder: (context, state) => const CommunityScreen(),
      ),
      GoRoute(
        path: '/referrals',
        builder: (context, state) => const ReferralsScreen(),
      ),
      GoRoute(
        path: '/marketplace',
        builder: (context, state) => const MarketplaceScreen(),
      ),
      GoRoute(
        path: '/marketplace/dashboard',
        builder: (context, state) => const ProfessionalDashboardScreen(),
      ),
      GoRoute(
        path: '/consultations',
        builder: (context, state) => const ConsultationsScreen(),
      ),
      GoRoute(
        path: '/consultations/:id',
        builder: (context, state) => ConsultationChatScreen(
          consultationId: state.pathParameters['id'] ?? '',
        ),
      ),
      GoRoute(
        path: '/whitelabel',
        builder: (context, state) => const WhiteLabelScreen(),
      ),
      GoRoute(
        path: '/health-sync',
        builder: (context, state) => const HealthSyncScreen(),
      ),
      GoRoute(
        path: '/ai-coach',
        builder: (context, state) => const AiCoachScreen(),
      ),
      GoRoute(
        path: '/ai-workout-plan',
        builder: (context, state) => const AiWorkoutPlanScreen(),
      ),
      GoRoute(
        path: '/premium',
        builder: (context, state) => const PremiumScreen(),
      ),

      // ── Bottom Navigation Shell ──
      ShellRoute(
        builder: (context, state, child) => MainShell(child: child),
        routes: [
          GoRoute(
            path: '/home',
            builder: (context, state) => const HomeScreen(),
          ),
          GoRoute(
            path: '/workouts',
            builder: (context, state) => const WorkoutTemplatesScreen(),
          ),
          GoRoute(
            path: '/history',
            builder: (context, state) => const HistoryScreen(),
          ),
          GoRoute(
            path: '/evolution',
            builder: (context, state) => const EvolutionScreen(),
          ),
          GoRoute(
            path: '/profile',
            builder: (context, state) => const ProfileScreen(),
          ),
        ],
      ),
    ],
  );
}

/// Bottom navigation bar shell.
class MainShell extends StatefulWidget {
  const MainShell({required this.child, super.key});
  final Widget child;

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  int _currentIndex = 0;

  @override
  Widget build(BuildContext context) {
    final location = GoRouterState.of(context).uri.path;
    _currentIndex = _indexForPath(location);

    return Scaffold(
      body: widget.child,
      bottomNavigationBar: NavigationBar(
        selectedIndex: _currentIndex,
        onDestinationSelected: (index) {
          final routes = [
            '/home',
            '/workouts',
            '/history',
            '/evolution',
            '/profile',
          ];
          context.go(routes[index]);
        },
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), label: 'Home'),
          NavigationDestination(
              icon: Icon(Icons.fitness_center_outlined), label: 'Treinos'),
          NavigationDestination(
              icon: Icon(Icons.history_outlined), label: 'Histórico'),
          NavigationDestination(
              icon: Icon(Icons.trending_up_outlined), label: 'Evolução'),
          NavigationDestination(
              icon: Icon(Icons.person_outline), label: 'Perfil'),
        ],
      ),
    );
  }

  int _indexForPath(String path) {
    if (path.startsWith('/workouts')) return 1;
    if (path.startsWith('/history')) return 2;
    if (path.startsWith('/evolution')) return 3;
    if (path.startsWith('/profile')) return 4;
    return 0; // default to home
  }
}
