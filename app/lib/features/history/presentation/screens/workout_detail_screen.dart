import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../core/services/pdf_export_service.dart';
import '../../../../core/services/workout_share_service.dart';
import '../../../../shared/di/providers.dart';
import '../../../workouts/domain/entities/exercise.dart';
import '../../../workouts/domain/entities/workout_session.dart';

/// Workout Detail Screen — Full breakdown of a completed workout session.
class WorkoutDetailScreen extends ConsumerWidget {

  const WorkoutDetailScreen({required this.session, super.key});
  final WorkoutSession session;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      appBar: AppBar(
        title: Text(session.name),
        actions: [
          ShareWorkoutButton(session: session),
          ExportPdfButton(session: session),
        ],
      ),
      body: CustomScrollView(
        slivers: [
          // ── Summary Card ──
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.all(IronSpacing.md),
              child: Container(
                padding: const EdgeInsets.all(IronSpacing.md),
                decoration: BoxDecoration(
                  color: IronColors.surfaceCard,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: IronColors.border),
                ),
                child: Row(
                  children: [
                    Expanded(child: _buildStat(context, '⏱️ Duração', '${session.durationMinutes ?? 0} min')),
                    const SizedBox(width: IronSpacing.md),
                    Expanded(child: _buildStat(context, '💪 Exercícios', '${session.exercises.length}')),
                    const SizedBox(width: IronSpacing.md),
                    Expanded(child: _buildStat(context, '📊 Volume', '${(session.totalVolumeKg / 1000).toStringAsFixed(1)}t')),
                  ],
                ),
              ),
            ),
          ),

          // ── Exercises ──
          SliverPadding(
            padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
            sliver: SliverList(
              delegate: SliverChildBuilderDelegate(
                (context, index) {
                  final exercise = session.exercises[index];
                  return _ExerciseDetailCard(exercise: exercise, index: index);
                },
                childCount: session.exercises.length,
              ),
            ),
          ),

          // ── Notes ──
          if (session.notes != null && session.notes!.isNotEmpty)
            SliverPadding(
              padding: const EdgeInsets.all(IronSpacing.md),
              sliver: SliverToBoxAdapter(
                child: Container(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  decoration: BoxDecoration(
                    color: IronColors.surfaceElevated,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '📝 Observações',
                        style: Theme.of(context).textTheme.titleSmall,
                      ),
                      const SizedBox(height: 8),
                      Text(
                        session.notes!,
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
              ),
            ),

          const SliverToBoxAdapter(child: SizedBox(height: IronSpacing.xl)),
        ],
      ),
    );
  }

  Widget _buildStat(BuildContext context, String label, String value) {
    return Column(
      children: [
        Text(
          value,
          style: Theme.of(context).textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.bold,
                color: IronColors.orange,
              ),
        ),
        Text(
          label,
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ],
    );
  }
}

class _ExerciseDetailCard extends ConsumerWidget {

  const _ExerciseDetailCard({required this.exercise, required this.index});
  final SessionExercise exercise;
  final int index;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return FutureBuilder<Exercise?>(
      future: ref.read(exerciseRepositoryProvider).getExerciseById(exercise.exerciseId),
      builder: (context, snapshot) {
        final exerciseName = snapshot.data?.name ?? 'Exercício ${index + 1}';
        final muscleGroup = snapshot.data?.muscleGroupId;
        final groupColor = _groupColor(muscleGroup);

        return Card(
          margin: const EdgeInsets.only(bottom: IronSpacing.sm),
          child: ListTile(
            leading: CircleAvatar(
              backgroundColor: groupColor.withValues(alpha: 0.2),
              child: Icon(Icons.fitness_center, color: groupColor, size: 20),
            ),
            title: Text(exerciseName),
            subtitle: exercise.notes != null
                ? Text(exercise.notes!, maxLines: 1, overflow: TextOverflow.ellipsis)
                : null,
            trailing: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  '${exercise.sets ?? 0}×${exercise.reps ?? 0}',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                const SizedBox(width: 8),
                Text(
                  '${exercise.weightKg?.toStringAsFixed(1) ?? 0}kg',
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.bold,
                        color: IronColors.orange,
                      ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Color _groupColor(String? groupId) {
    switch (groupId) {
      case 'mg_chest':
        return IronColors.chest;
      case 'mg_back':
        return IronColors.back;
      case 'mg_legs':
        return IronColors.legs;
      case 'mg_shoulders':
        return IronColors.shoulders;
      case 'mg_biceps':
        return IronColors.biceps;
      case 'mg_triceps':
        return IronColors.triceps;
      case 'mg_core':
        return IronColors.core;
      case 'mg_cardio':
        return IronColors.cardio;
      default:
        return IronColors.textSecondary;
    }
  }
}
