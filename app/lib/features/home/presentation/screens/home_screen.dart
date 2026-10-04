import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/branding/iron_branding.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../shared/di/providers.dart';
import '../../../premium/domain/repositories/premium_repository.dart';
import '../../../profile/presentation/screens/notification_settings_screen.dart';
import '../../../workouts/presentation/screens/active_workout_screen.dart';
import '../viewmodels/home_viewmodel.dart';
import '../widgets/weekly_volume_chart.dart';

/// Home screen — Dashboard focused on primary action + progress overview.
class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  @override
  void initState() {
    super.initState();
    Future.microtask(() => ref.read(homeViewModelProvider.notifier).load());
  }

  bool _hasAiAccess() {
    final premiumRepository = ref.read(premiumRepositoryProvider);
    final authSession = ref.watch(authSessionProvider);
    return (authSession?.user.isPremium ?? false) ||
        premiumRepository.isFeatureAvailable(PremiumFeatureCodes.aiCoach) ||
        premiumRepository.isFeatureAvailable(PremiumFeatureCodes.aiWorkoutPlan);
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(homeViewModelProvider);
    final branding = ref.watch(runtimeBrandingProvider);
    final hasAiAccess = _hasAiAccess();

    String displayAppName = branding.appName;
    String? displayLogoUrl = branding.logoUrl;
    final cachedLogoPath =
        branding.cachedAppLogoPath ?? branding.cachedDashboardLogoPath;

    state.maybeWhen(
      loaded: (
        userName,
        gymName,
        logoUrl,
        currentStreak,
        longestStreak,
        level,
        levelTitle,
        xp,
        xpToNextLevel,
        weeklyGoal,
        weeklyProgress,
        totalWorkouts,
        totalVolumeKg,
        recentAchievements,
        recentTemplates,
      ) {
        if (gymName.isNotEmpty) displayAppName = gymName;
        if (logoUrl != null && logoUrl.isNotEmpty) displayLogoUrl = logoUrl;
      },
      orElse: () {},
    );

    final hasRemoteLogo = displayLogoUrl != null && displayLogoUrl!.isNotEmpty;
    final cachedLogoFile = () {
      final path = cachedLogoPath;
      if (path == null || path.isEmpty) return null;
      final file = File(path);
      return file.existsSync() ? file : null;
    }();

    return Scaffold(
      body: CustomScrollView(
        slivers: [
          SliverAppBar(
            floating: true,
            title: Row(
              children: [
                SizedBox(
                  width: 26,
                  height: 26,
                  child: hasRemoteLogo
                      ? ClipRRect(
                          borderRadius: BorderRadius.circular(6),
                          child: Image.network(
                            displayLogoUrl!,
                            fit: BoxFit.cover,
                            errorBuilder: (_, __, ___) =>
                                SvgPicture.asset(IronBrandAssets.icon),
                          ),
                        )
                      : cachedLogoFile != null
                          ? ClipRRect(
                              borderRadius: BorderRadius.circular(6),
                              child: Image.file(
                                cachedLogoFile,
                                fit: BoxFit.cover,
                                errorBuilder: (_, __, ___) =>
                                    SvgPicture.asset(IronBrandAssets.icon),
                              ),
                            )
                          : SvgPicture.asset(IronBrandAssets.icon),
                ),
                const SizedBox(width: 8),
                Text(
                  displayAppName,
                  style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        color: branding.primaryColor,
                        fontWeight: FontWeight.bold,
                      ),
                ),
              ],
            ),
            actions: [
              IconButton(
                tooltip: 'Notificações',
                icon: const Icon(Icons.notifications_outlined),
                // O sino tinha `onPressed: () {}`: apertava e não acontecia
                // nada. A tela de ajustes de notificação já existe e o perfil
                // já a abre assim.
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (context) => const NotificationSettingsScreen(),
                  ),
                ),
              ),
            ],
          ),
          SliverToBoxAdapter(
            child: state.when(
              initial: () => const SizedBox.shrink(),
              loading: () => const SizedBox(
                height: 300,
                child: Center(child: CircularProgressIndicator()),
              ),
              loaded: (
                userName,
                gymName,
                logoUrl,
                currentStreak,
                longestStreak,
                level,
                levelTitle,
                xp,
                xpToNextLevel,
                weeklyGoal,
                weeklyProgress,
                totalWorkouts,
                totalVolumeKg,
                recentAchievements,
                recentTemplates,
              ) =>
                  _buildLoadedContent(
                context,
                userName,
                currentStreak,
                longestStreak,
                level,
                levelTitle,
                xp,
                xpToNextLevel,
                weeklyGoal,
                weeklyProgress,
                totalWorkouts,
                totalVolumeKg,
                recentAchievements,
                recentTemplates,
                hasAiAccess,
              ),
              error: (message) => _buildError(context, message),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildLoadedContent(
    BuildContext context,
    String userName,
    int currentStreak,
    int longestStreak,
    int level,
    String levelTitle,
    int xp,
    int xpToNextLevel,
    int weeklyGoal,
    int weeklyProgress,
    int totalWorkouts,
    double totalVolumeKg,
    List<dynamic> recentAchievements,
    List<dynamic> recentTemplates,
    bool hasAiAccess,
  ) {
    final remaining = (weeklyGoal - weeklyProgress).clamp(0, 99);
    final weeklyDone = weeklyProgress >= weeklyGoal;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(
            IronSpacing.md,
            IronSpacing.md,
            IronSpacing.md,
            IronSpacing.sm,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Bom treino, $userName',
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: IronSpacing.xs),
              Text(
                weeklyDone
                    ? 'Meta da semana concluída. Excelente ritmo.'
                    : 'Faltam $remaining treino(s) para sua meta semanal.',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
            ],
          ),
        ),

        // 1) Ação principal
        _buildPrimaryActionCard(
          context,
          weeklyProgress: weeklyProgress,
          weeklyGoal: weeklyGoal,
          hasTemplates: recentTemplates.isNotEmpty,
        ),

        const SizedBox(height: IronSpacing.md),

        // 2) Progresso semanal
        _buildProgressSection(
          context,
          weeklyProgress: weeklyProgress,
          weeklyGoal: weeklyGoal,
          level: level,
          levelTitle: levelTitle,
          xp: xp,
          xpToNextLevel: xpToNextLevel,
          currentStreak: currentStreak,
          longestStreak: longestStreak,
          totalWorkouts: totalWorkouts,
          totalVolumeKg: totalVolumeKg,
        ),

        const SizedBox(height: IronSpacing.md),

        // 3) Continuar treino
        _buildContinueTrainingSection(context, recentTemplates),

        const SizedBox(height: IronSpacing.md),

        // 4) Overview do app
        _buildOverviewSection(context, hasAiAccess),

        const SizedBox(height: IronSpacing.md),

        // 5) Conquistas
        _buildAchievementsSection(context, recentAchievements),

        const SizedBox(height: IronSpacing.xl),
      ],
    );
  }

  Widget _buildPrimaryActionCard(
    BuildContext context, {
    required int weeklyProgress,
    required int weeklyGoal,
    required bool hasTemplates,
  }) {
    final remaining = (weeklyGoal - weeklyProgress).clamp(0, 99);
    final done = weeklyProgress >= weeklyGoal;

    final title = hasTemplates ? 'Ação principal' : 'Primeiro passo';
    final message = hasTemplates
        ? (done
            ? 'Meta semanal concluída. Continue treinando para ganhar mais XP.'
            : 'Faltam $remaining treino(s) para concluir sua meta da semana.')
        : 'Crie seu primeiro treino para começar sua evolução.';

    return Container(
      margin: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            IronColors.orange.withValues(alpha: 0.24),
            IronColors.surfaceCard,
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: done
              ? IronColors.success.withValues(alpha: 0.6)
              : IronColors.orange.withValues(alpha: 0.45),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
          ),
          const SizedBox(height: IronSpacing.sm),
          Text(message, style: Theme.of(context).textTheme.bodyMedium),
          const SizedBox(height: IronSpacing.md),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton.icon(
              onPressed: () => context.go('/workouts'),
              icon: Icon(hasTemplates ? Icons.play_arrow : Icons.add),
              label: Text(hasTemplates
                  ? (done ? 'Novo treino' : 'Iniciar treino')
                  : 'Criar treino'),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildProgressSection(
    BuildContext context, {
    required int weeklyProgress,
    required int weeklyGoal,
    required int level,
    required String levelTitle,
    required int xp,
    required int xpToNextLevel,
    required int currentStreak,
    required int longestStreak,
    required int totalWorkouts,
    required double totalVolumeKg,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
          child: Text(
            'Seu ritmo na semana',
            style: Theme.of(context).textTheme.titleMedium,
          ),
        ),
        const SizedBox(height: IronSpacing.sm),
        _buildWeeklyGoalCard(context, weeklyProgress, weeklyGoal),
        const SizedBox(height: IronSpacing.md),
        _buildLevelCard(context, level, levelTitle, xp, xpToNextLevel),
        const SizedBox(height: IronSpacing.md),
        _buildYearlyProgressCard(context),
        const SizedBox(height: IronSpacing.md),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
          child: Row(
            children: [
              Expanded(
                child: _buildStreakCard(context, currentStreak, longestStreak),
              ),
              const SizedBox(width: IronSpacing.md),
              Expanded(
                child: _buildStatsCard(context, totalWorkouts, totalVolumeKg),
              ),
            ],
          ),
        ),
        const SizedBox(height: IronSpacing.md),
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: IronSpacing.md),
          child: WeeklyVolumeChart(),
        ),
      ],
    );
  }

  Widget _buildContinueTrainingSection(
    BuildContext context,
    List<dynamic> templates,
  ) {
    if (templates.isEmpty) {
      return Container(
        margin: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
        padding: const EdgeInsets.all(IronSpacing.md),
        decoration: BoxDecoration(
          color: IronColors.surfaceCard,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: IronColors.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Continuar treino',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: IronSpacing.sm),
            Text(
              'Você ainda não tem treinos salvos.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: IronSpacing.md),
            ElevatedButton.icon(
              onPressed: () => context.go('/workouts'),
              icon: const Icon(Icons.add),
              label: const Text('Criar meu primeiro treino'),
            ),
          ],
        ),
      );
    }

    return _buildTemplatesSection(context, templates);
  }

  Widget _buildTemplatesSection(
    BuildContext context,
    List<dynamic> templates,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
          child: Text(
            'Continuar treino',
            style: Theme.of(context).textTheme.titleMedium,
          ),
        ),
        const SizedBox(height: IronSpacing.sm),
        SizedBox(
          height: 140,
          child: ListView.builder(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
            itemCount: templates.length,
            itemBuilder: (context, index) {
              final template = templates[index];
              return GestureDetector(
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => ActiveWorkoutScreen(template: template),
                    ),
                  );
                },
                child: Container(
                  width: 170,
                  margin: const EdgeInsets.only(right: IronSpacing.sm),
                  padding: const EdgeInsets.all(IronSpacing.md),
                  decoration: BoxDecoration(
                    color: IronColors.surfaceCard,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: IronColors.border),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: IronColors.orange.withValues(alpha: 0.2),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: const Icon(
                          Icons.fitness_center,
                          color: IronColors.orange,
                          size: 22,
                        ),
                      ),
                      const SizedBox(height: IronSpacing.sm),
                      Text(
                        template.name,
                        style: Theme.of(context).textTheme.titleSmall?.copyWith(
                              fontWeight: FontWeight.bold,
                            ),
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                      const Spacer(),
                      Text(
                        '${template.exercises.length} exercícios',
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                              color: IronColors.textTertiary,
                            ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildOverviewSection(BuildContext context, bool hasAiAccess) {
    final items = [
      const _OverviewItem(
        title: 'Treinos',
        description: 'Crie ou inicie um treino em segundos.',
        icon: Icons.fitness_center,
        route: '/workouts',
        cta: 'Meus Treinos',
        state: _OverviewItemState.enabled,
      ),
      const _OverviewItem(
        title: 'Histórico',
        description: 'Revise sessões e filtros por período/exercício.',
        icon: Icons.history,
        route: '/history',
        cta: 'Ver Histórico',
        state: _OverviewItemState.enabled,
      ),
      const _OverviewItem(
        title: 'Evolução',
        description: 'Acompanhe progresso real por exercício.',
        icon: Icons.trending_up,
        route: '/evolution',
        cta: 'Abrir Evolução',
        state: _OverviewItemState.enabled,
      ),
      _OverviewItem(
        title: 'IA',
        description: hasAiAccess
            ? 'Sugestões e planos com IA baseados no seu histórico.'
            : 'IA personalizada para acelerar sua evolução. Disponível no Premium.',
        icon: Icons.auto_awesome,
        route: hasAiAccess ? '/ai-coach' : '/premium',
        cta: hasAiAccess ? 'Abrir IA' : 'Ver planos',
        state: hasAiAccess
            ? _OverviewItemState.enabled
            : _OverviewItemState.lockedPremium,
      ),
    ];

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Overview do app',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: IronSpacing.sm),
          LayoutBuilder(
            builder: (context, constraints) {
              final cardWidth = (constraints.maxWidth - IronSpacing.sm) / 2;
              return Wrap(
                spacing: IronSpacing.sm,
                runSpacing: IronSpacing.sm,
                children: items.map((item) {
                  return SizedBox(
                    width: cardWidth,
                    child: _buildOverviewCard(context, item),
                  );
                }).toList(),
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _buildOverviewCard(BuildContext context, _OverviewItem item) {
    final isLocked = item.state == _OverviewItemState.lockedPremium;

    return Container(
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: IronColors.orange.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Icon(item.icon, color: IronColors.orange, size: 18),
              ),
              const Spacer(),
              if (isLocked)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: IronSpacing.sm,
                    vertical: IronSpacing.xs,
                  ),
                  decoration: BoxDecoration(
                    color: IronColors.warning.withValues(alpha: 0.2),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: const Text(
                    'Premium',
                    style: TextStyle(
                      color: IronColors.warning,
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: IronSpacing.sm),
          Text(
            item.title,
            style: Theme.of(context).textTheme.titleSmall,
          ),
          const SizedBox(height: IronSpacing.xs),
          Text(
            item.description,
            style: Theme.of(context).textTheme.bodySmall,
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
          ),
          const SizedBox(height: IronSpacing.sm),
          TextButton(
            onPressed: () {
              if (item.route == '/premium') {
                context.push(item.route);
                return;
              }
              context.go(item.route);
            },
            style: TextButton.styleFrom(padding: EdgeInsets.zero),
            child: Text(item.cta),
          ),
        ],
      ),
    );
  }

  Widget _buildYearlyProgressCard(BuildContext context) {
    final yearlyAsync = ref.watch(yearlyProgressProvider);
    return yearlyAsync.maybeWhen(
      data: (record) {
        final goal = record.$1;
        final done = record.$2;
        if (goal == 0) return const SizedBox.shrink();
        final progress = (done / goal).clamp(0.0, 1.0);
        final remaining = (goal - done).clamp(0, goal);
        final year = DateTime.now().year;
        return Container(
          margin: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
          padding: const EdgeInsets.all(IronSpacing.md),
          decoration: BoxDecoration(
            color: IronColors.surfaceCard,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: IronColors.border),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.flag_outlined,
                      size: 18, color: IronColors.orange),
                  const SizedBox(width: 6),
                  Text(
                    'Meta $year',
                    style: Theme.of(context).textTheme.titleSmall,
                  ),
                  const Spacer(),
                  Text(
                    '$done / $goal treinos',
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: IronColors.textSecondary,
                        ),
                  ),
                ],
              ),
              const SizedBox(height: IronSpacing.sm),
              ClipRRect(
                borderRadius: BorderRadius.circular(4),
                child: LinearProgressIndicator(
                  value: progress,
                  minHeight: 6,
                  backgroundColor: IronColors.border,
                  color:
                      progress >= 1.0 ? IronColors.success : IronColors.orange,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                progress >= 1.0
                    ? 'Meta anual conclu\u00edda! Parab\u00e9ns.'
                    : 'Faltam $remaining treinos para concluir sua meta de $year.',
                style: Theme.of(context)
                    .textTheme
                    .bodySmall
                    ?.copyWith(color: IronColors.textSecondary),
              ),
            ],
          ),
        );
      },
      orElse: () => const SizedBox.shrink(),
    );
  }

  Widget _buildLevelCard(
    BuildContext context,
    int level,
    String levelTitle,
    int xp,
    int xpToNextLevel,
  ) {
    final progress = xpToNextLevel > 0 ? xp / xpToNextLevel : 0.0;

    return Container(
      margin: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        children: [
          Row(
            children: [
              CircleAvatar(
                radius: 24,
                backgroundColor: IronColors.orange.withValues(alpha: 0.2),
                child: Text(
                  '$level',
                  style: const TextStyle(
                    color: IronColors.orange,
                    fontWeight: FontWeight.bold,
                    fontSize: 18,
                  ),
                ),
              ),
              const SizedBox(width: IronSpacing.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      levelTitle,
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    Text(
                      '$xp / $xpToNextLevel XP',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: IronSpacing.sm),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: progress.clamp(0.0, 1.0),
              backgroundColor: IronColors.border,
              valueColor: const AlwaysStoppedAnimation(IronColors.orange),
              minHeight: 6,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStreakCard(
    BuildContext context,
    int currentStreak,
    int longestStreak,
  ) {
    return Container(
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        children: [
          const Text('🔥', style: TextStyle(fontSize: 24)),
          const SizedBox(height: 4),
          Text(
            '$currentStreak',
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  color: IronColors.orange,
                  fontWeight: FontWeight.bold,
                ),
          ),
          Text(
            'dias seguidos',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SizedBox(height: 4),
          Text(
            'Recorde: $longestStreak',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: IronColors.textTertiary,
                ),
          ),
        ],
      ),
    );
  }

  Widget _buildStatsCard(
    BuildContext context,
    int totalWorkouts,
    double totalVolumeKg,
  ) {
    return Container(
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        children: [
          const Icon(Icons.fitness_center,
              size: 24, color: IronColors.textSecondary),
          const SizedBox(height: 4),
          Text(
            '$totalWorkouts',
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          Text(
            'treinos',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SizedBox(height: 4),
          Text(
            '${(totalVolumeKg / 1000).toStringAsFixed(1)}t',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: IronColors.textTertiary,
                ),
          ),
        ],
      ),
    );
  }

  Widget _buildWeeklyGoalCard(
    BuildContext context,
    int progress,
    int goal,
  ) {
    final pct = goal > 0 ? (progress / goal).clamp(0.0, 1.0) : 0.0;

    return Container(
      margin: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Meta da semana',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              Text(
                '$progress / $goal',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                      color: pct >= 1.0
                          ? IronColors.success
                          : IronColors.textSecondary,
                    ),
              ),
            ],
          ),
          const SizedBox(height: IronSpacing.sm),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: pct,
              backgroundColor: IronColors.border,
              valueColor: AlwaysStoppedAnimation(
                pct >= 1.0 ? IronColors.success : IronColors.orange,
              ),
              minHeight: 8,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildAchievementsSection(
    BuildContext context,
    List<dynamic> achievements,
  ) {
    if (achievements.isEmpty) {
      return Container(
        margin: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
        padding: const EdgeInsets.all(IronSpacing.md),
        decoration: BoxDecoration(
          color: IronColors.surfaceCard,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: IronColors.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Conquistas',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: IronSpacing.sm),
            Text(
              'Complete treinos para desbloquear suas primeiras conquistas.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
          child: Text(
            'Conquistas recentes',
            style: Theme.of(context).textTheme.titleMedium,
          ),
        ),
        const SizedBox(height: IronSpacing.sm),
        SizedBox(
          height: 100,
          child: ListView.builder(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
            itemCount: achievements.length,
            itemBuilder: (context, index) {
              final achievement = achievements[index];
              return Container(
                width: 96,
                margin: const EdgeInsets.only(right: IronSpacing.sm),
                padding: const EdgeInsets.all(IronSpacing.sm),
                decoration: BoxDecoration(
                  color: IronColors.surfaceCard,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: IronColors.border),
                ),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Icon(Icons.emoji_events,
                        color: IronColors.warning, size: 28),
                    const SizedBox(height: 4),
                    Text(
                      achievement.name ?? '🏆',
                      style: Theme.of(context).textTheme.bodySmall,
                      textAlign: TextAlign.center,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ],
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildError(BuildContext context, String message) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.lg),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.error_outline, size: 48, color: IronColors.error),
            const SizedBox(height: IronSpacing.md),
            Text(
              message,
              style: Theme.of(context).textTheme.bodyMedium,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: IronSpacing.lg),
            ElevatedButton(
              onPressed: () => ref.read(homeViewModelProvider.notifier).load(),
              child: const Text('Tentar novamente'),
            ),
          ],
        ),
      ),
    );
  }
}

enum _OverviewItemState { enabled, lockedPremium }

class _OverviewItem {
  const _OverviewItem({
    required this.title,
    required this.description,
    required this.icon,
    required this.route,
    required this.cta,
    required this.state,
  });

  final String title;
  final String description;
  final IconData icon;
  final String route;
  final String cta;
  final _OverviewItemState state;
}
