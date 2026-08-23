import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../domain/entities/gamification.dart';

/// Achievements screen — show unlocked and locked achievements.
class AchievementsScreen extends ConsumerStatefulWidget {
  const AchievementsScreen({super.key});

  @override
  ConsumerState<AchievementsScreen> createState() => _AchievementsScreenState();
}

class _AchievementsScreenState extends ConsumerState<AchievementsScreen> {
  List<Achievement> _achievements = [];
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadAchievements();
  }

  Future<void> _loadAchievements() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final repository = ref.read(gamificationRepositoryProvider);
      final achievements = await repository.getAllAchievements();
      setState(() {
        _achievements = achievements;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _isLoading = false;
        _error = 'Não foi possível carregar conquistas.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final unlocked = _achievements.where((a) => a.isUnlocked).toList();
    final locked = _achievements.where((a) => !a.isUnlocked).toList();

    return Scaffold(
      appBar: AppBar(title: const Text('Conquistas')),
      body: _isLoading
          ? const AsyncLoadingView(
              topSpacing: 160,
              message: 'Carregando conquistas...',
            )
          : _error != null
              ? Padding(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: AsyncErrorView(
                    message: _error!,
                    onRetry: _loadAchievements,
                  ),
                )
              : CustomScrollView(
                  slivers: [
                    // ── Summary ─
                    SliverToBoxAdapter(
                      child: Padding(
                        padding: const EdgeInsets.all(IronSpacing.md),
                        child: Row(
                          children: [
                            Expanded(
                              child: _buildSummaryCard(
                                context,
                                'Desbloqueadas',
                                '${unlocked.length}',
                                IronColors.success,
                              ),
                            ),
                            const SizedBox(width: IronSpacing.md),
                            Expanded(
                              child: _buildSummaryCard(
                                context,
                                'Bloqueadas',
                                '${locked.length}',
                                IronColors.textTertiary,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),

                    // ── Unlocked ──
                    if (unlocked.isNotEmpty) ...[
                      _buildSectionHeader(context, 'Desbloqueadas 🏆'),
                      SliverPadding(
                        padding: const EdgeInsets.symmetric(
                          horizontal: IronSpacing.md,
                        ),
                        sliver: SliverList(
                          delegate: SliverChildBuilderDelegate(
                            (context, index) => _buildAchievementCard(
                              context,
                              unlocked[index],
                              isUnlocked: true,
                            ),
                            childCount: unlocked.length,
                          ),
                        ),
                      ),
                    ],

                    // ── Locked ──
                    if (locked.isNotEmpty) ...[
                      _buildSectionHeader(context, 'Bloqueadas 🔒'),
                      SliverPadding(
                        padding: const EdgeInsets.symmetric(
                          horizontal: IronSpacing.md,
                        ),
                        sliver: SliverList(
                          delegate: SliverChildBuilderDelegate(
                            (context, index) => _buildAchievementCard(
                              context,
                              locked[index],
                              isUnlocked: false,
                            ),
                            childCount: locked.length,
                          ),
                        ),
                      ),
                    ],

                    // ── Empty State ──
                    if (_achievements.isEmpty)
                      const SliverToBoxAdapter(
                        child: Padding(
                          padding: EdgeInsets.all(IronSpacing.md),
                          child: AsyncEmptyView(
                            icon: Icons.emoji_events_outlined,
                            title: 'Nenhuma conquista disponível',
                            subtitle:
                                'Complete treinos para desbloquear medalhas.',
                          ),
                        ),
                      ),
                  ],
                ),
    );
  }

  Widget _buildSummaryCard(
    BuildContext context,
    String label,
    String value,
    Color color,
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
          Text(
            value,
            style: Theme.of(context).textTheme.displayLarge?.copyWith(
                  color: color,
                  fontWeight: FontWeight.bold,
                ),
          ),
          Text(
            label,
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }

  Widget _buildSectionHeader(BuildContext context, String title) {
    return SliverToBoxAdapter(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(
            IronSpacing.md, IronSpacing.md, IronSpacing.md, IronSpacing.sm),
        child: Text(
          title,
          style: Theme.of(context).textTheme.titleMedium,
        ),
      ),
    );
  }

  Widget _buildAchievementCard(
    BuildContext context,
    Achievement achievement, {
    required bool isUnlocked,
  }) {
    return Card(
      margin: const EdgeInsets.only(bottom: IronSpacing.sm),
      color: isUnlocked
          ? IronColors.warning.withValues(alpha: 0.1)
          : IronColors.surfaceCard,
      child: ListTile(
        leading: Icon(
          isUnlocked ? Icons.emoji_events : Icons.lock_outline,
          color: isUnlocked ? IronColors.warning : IronColors.textTertiary,
          size: 28,
        ),
        title: Text(
          achievement.name,
          style: TextStyle(
            color:
                isUnlocked ? IronColors.textPrimary : IronColors.textTertiary,
          ),
        ),
        subtitle: Text(
          achievement.description,
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ),
    );
  }
}
