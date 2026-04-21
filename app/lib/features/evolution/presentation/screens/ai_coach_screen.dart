import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../../premium/domain/repositories/premium_repository.dart';
import '../../../premium/presentation/screens/premium_screen.dart';
import '../../domain/services/ai_progression_service.dart';

class AiCoachScreen extends ConsumerStatefulWidget {
  const AiCoachScreen({super.key});

  @override
  ConsumerState<AiCoachScreen> createState() => _AiCoachScreenState();
}

class _AiCoachScreenState extends ConsumerState<AiCoachScreen> {
  final _service = const AiProgressionService();
  List<AiSuggestion> _suggestions = const [];
  bool _isLoading = true;
  bool _hasAccess = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadSuggestions();
  }

  Future<void> _loadSuggestions() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final premiumRepo = ref.read(premiumRepositoryProvider);
      final sessionIsPremium = ref.read(authSessionProvider)?.user.isPremium ?? false;
      final hasAccess = sessionIsPremium ||
          premiumRepo.isFeatureAvailable(PremiumFeatureCodes.aiCoach);
      if (!hasAccess) {
        setState(() {
          _hasAccess = false;
          _isLoading = false;
        });
        return;
      }

      final sessionRepo = ref.read(workoutSessionRepositoryProvider);
      final profileRepo = ref.read(userProfileRepositoryProvider);
      final gamificationRepo = ref.read(gamificationRepositoryProvider);

      final sessions = await sessionRepo.getHistory(
        from: DateTime.now().subtract(const Duration(days: 45)),
      );
      final profile = await profileRepo.getProfile();
      final streak = await gamificationRepo.getStreak();
      final level = await gamificationRepo.getUserLevel();

      final suggestions = _service.generate(
        sessions: sessions,
        weeklyGoal: profile?.weeklyGoal ?? 4,
        streak: streak,
        level: level,
      );

      setState(() {
        _hasAccess = true;
        _suggestions = suggestions;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _error = e.toString();
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('AI Coach'),
        actions: [
          IconButton(
            tooltip: 'Criar treino com IA',
            onPressed: _hasAccess ? () => context.push('/ai-workout-plan') : null,
            icon: const Icon(Icons.auto_awesome),
          ),
          IconButton(
            onPressed: _isLoading ? null : _loadSuggestions,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _isLoading
          ? const AsyncLoadingView(
              topSpacing: 140,
              message: 'Gerando sugestões do AI Coach...',
            )
          : !_hasAccess
              ? _buildPremiumLockedState(context)
          : _error != null
              ? Padding(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: AsyncErrorView(
                    message: 'Falha ao gerar sugestões: $_error',
                    onRetry: _loadSuggestions,
                  ),
                )
              : _suggestions.isEmpty
                  ? const Padding(
                      padding: EdgeInsets.all(IronSpacing.md),
                      child: AsyncEmptyView(
                        icon: Icons.lightbulb_outline,
                        title: 'Nenhuma sugestão no momento',
                        subtitle:
                            'Continue treinando para o AI Coach gerar recomendações personalizadas.',
                      ),
                    )
                  : ListView.separated(
                      padding: const EdgeInsets.all(IronSpacing.md),
                      itemCount: _suggestions.length,
                      separatorBuilder: (_, __) =>
                          const SizedBox(height: IronSpacing.sm),
                      itemBuilder: (context, index) {
                        final suggestion = _suggestions[index];
                        return Card(
                          child: ListTile(
                            leading: Icon(_iconFor(suggestion.code)),
                            title: Text(suggestion.title),
                            subtitle: Text(suggestion.description),
                            trailing: _PriorityChip(score: suggestion.priority),
                          ),
                        );
                      },
                    ),
    );
  }

  Widget _buildPremiumLockedState(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.lg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.workspace_premium, size: 56, color: IronColors.warning),
            const SizedBox(height: IronSpacing.md),
            Text(
              'AI Coach é exclusivo do Premium',
              style: Theme.of(context).textTheme.titleMedium,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: IronSpacing.sm),
            Text(
              'Desbloqueie sugestões personalizadas e planos com IA.',
              style: Theme.of(context).textTheme.bodyMedium,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: IronSpacing.md),
            ElevatedButton(
              onPressed: () {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (context) => const PremiumScreen(),
                  ),
                );
              },
              child: const Text('Ver planos'),
            ),
          ],
        ),
      ),
    );
  }

  IconData _iconFor(String code) {
    switch (code) {
      case 'frequency_gap':
      case 'consistency_positive':
        return Icons.event_repeat_outlined;
      case 'volume_drop':
      case 'volume_up':
        return Icons.insights_outlined;
      case 'plateau_detected':
        return Icons.trending_flat_outlined;
      case 'exercise_variety':
        return Icons.shuffle_outlined;
      case 'streak_push':
      case 'streak_recover':
        return Icons.local_fire_department_outlined;
      case 'level_progress':
        return Icons.trending_up_outlined;
      default:
        return Icons.lightbulb_outline;
    }
  }
}

class _PriorityChip extends StatelessWidget {
  const _PriorityChip({required this.score});

  final int score;

  @override
  Widget build(BuildContext context) {
    final color = score >= 90
        ? IronColors.error
        : score >= 75
            ? IronColors.warning
            : IronColors.success;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.15),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Text(
        '$score',
        style: TextStyle(
          fontWeight: FontWeight.bold,
          color: color,
        ),
      ),
    );
  }
}
