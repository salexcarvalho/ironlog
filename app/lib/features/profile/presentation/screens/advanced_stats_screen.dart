import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:fl_chart/fl_chart.dart';

import '../../../../core/branding/branding_view.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/services/csv_export_service.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../../premium/domain/repositories/premium_repository.dart';
import '../../../premium/presentation/screens/premium_screen.dart';
import '../../../workouts/domain/entities/workout_session.dart';
import '../../../workouts/domain/entities/exercise.dart';

/// Advanced Statistics Screen — Premium feature.
class AdvancedStatsScreen extends ConsumerStatefulWidget {
  const AdvancedStatsScreen({super.key});

  @override
  ConsumerState<AdvancedStatsScreen> createState() =>
      _AdvancedStatsScreenState();
}

class _AdvancedStatsScreenState extends ConsumerState<AdvancedStatsScreen> {
  List<WorkoutSession> _sessions = [];
  List<Exercise> _exercises = [];
  bool _isLoading = true;
  bool _hasAccess = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final premiumRepo = ref.read(premiumRepositoryProvider);
      if (!premiumRepo.isFeatureAvailable(PremiumFeatureCodes.advancedStats)) {
        setState(() {
          _hasAccess = false;
          _isLoading = false;
        });
        return;
      }

      final sessionRepo = ref.read(workoutSessionRepositoryProvider);
      final exerciseRepo = ref.read(exerciseRepositoryProvider);

      final sessions = await sessionRepo.getHistory();
      final exercises = await exerciseRepo.getAllExercises();

      setState(() {
        _sessions = sessions;
        _exercises = exercises;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _isLoading = false;
        _error = 'Não foi possível carregar estatísticas avançadas.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return const Scaffold(
        body: AsyncLoadingView(
          topSpacing: 160,
          message: 'Carregando estatísticas...',
        ),
      );
    }

    if (_error != null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Estatísticas Avançadas')),
        body: Padding(
          padding: const EdgeInsets.all(IronSpacing.md),
          child: AsyncErrorView(
            message: _error!,
            onRetry: _loadData,
          ),
        ),
      );
    }

    if (!_hasAccess) {
      return Scaffold(
        appBar: AppBar(title: const Text('Estatísticas Avançadas')),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(
                  Icons.workspace_premium,
                  size: 56,
                  color: IronColors.warning,
                ),
                const SizedBox(height: 12),
                const Text(
                  'Feature exclusiva do Premium',
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 12),
                ElevatedButton(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => const PremiumScreen(),
                      ),
                    );
                  },
                  child: const Text('Ver planos'),
                ),
              ],
            ),
          ),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('Estatísticas Avançadas'),
        actions: [
          IconButton(
            icon: const Icon(Icons.file_download),
            tooltip: 'Exportar CSV',
            onPressed: _exportCsv,
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // ── Summary Cards ──
            _buildSummaryCards(context),

            const SizedBox(height: 24),

            // ── Weekly Volume Chart ──
            Text('Volume por Semana',
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 16),
            _buildWeeklyVolumeChart(context),

            const SizedBox(height: 24),

            // ── Muscle Group Distribution ──
            Text('Distribuição por Grupo Muscular',
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 16),
            _buildMuscleGroupChart(context),

            const SizedBox(height: 24),

            // ── Workout Frequency Heatmap ──
            Text('Frequência de Treinos',
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 16),
            _buildFrequencyHeatmap(context),

            const SizedBox(height: 24),

            // ── Personal Records ──
            Text('Recordes Pessoais',
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 16),
            _buildPersonalRecords(context),
          ],
        ),
      ),
    );
  }

  Widget _buildSummaryCards(BuildContext context) {
    final totalWorkouts = _sessions.length;
    final totalVolume =
        _sessions.fold<double>(0, (sum, s) => sum + s.totalVolumeKg);
    final avgDuration = totalWorkouts > 0
        ? _sessions.fold<int>(0, (sum, s) => sum + (s.durationMinutes ?? 0)) /
            totalWorkouts
        : 0;
    final totalExercises =
        _sessions.fold<int>(0, (sum, s) => sum + s.exercises.length);

    return Row(
      children: [
        Expanded(
            child: _buildSummaryCard(
                context, 'Treinos', '$totalWorkouts', Icons.fitness_center)),
        const SizedBox(width: 8),
        Expanded(
            child: _buildSummaryCard(context, 'Volume Total',
                '${(totalVolume / 1000).toStringAsFixed(1)}t', Icons.scale)),
        const SizedBox(width: 8),
        Expanded(
            child: _buildSummaryCard(context, 'Duração Média',
                '${avgDuration.toInt()}min', Icons.timer)),
        const SizedBox(width: 8),
        Expanded(
            child: _buildSummaryCard(
                context, 'Exercícios', '$totalExercises', Icons.list_alt)),
      ],
    );
  }

  Widget _buildSummaryCard(
      BuildContext context, String label, String value, IconData icon) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        children: [
          Icon(icon, color: IronColors.orange, size: 24),
          const SizedBox(height: 8),
          Text(value,
              style: Theme.of(context)
                  .textTheme
                  .titleMedium
                  ?.copyWith(fontWeight: FontWeight.bold)),
          Text(label, style: Theme.of(context).textTheme.bodySmall),
        ],
      ),
    );
  }

  Widget _buildWeeklyVolumeChart(BuildContext context) {
    // Group sessions by week
    final weeklyData = <int, double>{};
    for (final session in _sessions) {
      final weekNum = _getWeekNumber(session.startedAt);
      weeklyData[weekNum] = (weeklyData[weekNum] ?? 0) + session.totalVolumeKg;
    }

    if (weeklyData.isEmpty) {
      return const SizedBox(
          height: 200, child: Center(child: Text('Sem dados')));
    }

    final maxVolume = weeklyData.values.reduce((a, b) => a > b ? a : b);

    return SizedBox(
      height: 200,
      child: BarChart(
        BarChartData(
          gridData: FlGridData(show: false),
          titlesData: FlTitlesData(
            bottomTitles: AxisTitles(
              sideTitles: SideTitles(
                showTitles: true,
                getTitlesWidget: (value, meta) => Text(
                  'S${value.toInt()}',
                  style: const TextStyle(fontSize: 10),
                ),
              ),
            ),
            leftTitles: AxisTitles(
              sideTitles: SideTitles(
                showTitles: true,
                reservedSize: 40,
                getTitlesWidget: (value, meta) => Text(
                  '${(value / 1000).toStringAsFixed(0)}t',
                  style: const TextStyle(fontSize: 10),
                ),
              ),
            ),
            topTitles:
                const AxisTitles(sideTitles: SideTitles(showTitles: false)),
            rightTitles:
                const AxisTitles(sideTitles: SideTitles(showTitles: false)),
          ),
          borderData: FlBorderData(show: false),
          barGroups: weeklyData.entries
              .map((e) => BarChartGroupData(
                    x: e.key,
                    barRods: [
                      BarChartRodData(
                          toY: e.value, color: IronColors.orange, width: 16)
                    ],
                  ))
              .toList(),
        ),
      ),
    );
  }

  Widget _buildMuscleGroupChart(BuildContext context) {
    // Count exercises per muscle group
    final muscleGroupCount = <String, int>{};
    for (final session in _sessions) {
      for (final ex in session.exercises) {
        final exercise = _exercises.firstWhere(
          (e) => e.id == ex.exerciseId,
          orElse: () => Exercise(id: '', name: '', createdAt: DateTime(2000)),
        );
        final mgId = exercise.muscleGroupId ?? 'unknown';
        muscleGroupCount[mgId] = (muscleGroupCount[mgId] ?? 0) + 1;
      }
    }

    if (muscleGroupCount.isEmpty) {
      return const SizedBox(
          height: 200, child: Center(child: Text('Sem dados')));
    }

    final sections = muscleGroupCount.entries.map((e) {
      final color = _getMuscleGroupColor(e.key);
      return PieChartSectionData(
        value: e.value.toDouble(),
        title: '${e.value}',
        color: color,
        radius: 60,
        titleStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
      );
    }).toList();

    return SizedBox(
      height: 200,
      child: PieChart(
        PieChartData(
          sections: sections,
          centerSpaceRadius: 40,
          sectionsSpace: 2,
        ),
      ),
    );
  }

  Widget _buildFrequencyHeatmap(BuildContext context) {
    // Simple frequency display (last 4 weeks)
    final now = DateTime.now();
    final weeks = <Map<String, dynamic>>[];

    for (int i = 3; i >= 0; i--) {
      final weekStart = now.subtract(Duration(days: now.weekday + i * 7 - 1));
      final weekEnd = weekStart.add(const Duration(days: 6));

      int count = 0;
      for (final session in _sessions) {
        if (session.startedAt.isAfter(weekStart) &&
            session.startedAt.isBefore(weekEnd.add(const Duration(days: 1)))) {
          count++;
        }
      }

      weeks.add(
          {'label': '${weekStart.day}/${weekStart.month}', 'count': count});
    }

    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceAround,
      children: weeks.map((w) {
        final count = w['count'] as int;
        return Column(
          children: [
            Container(
              width: 40,
              height: 40,
              decoration: BoxDecoration(
                color: count > 0
                    ? IronColors.orange.withOpacity(0.2 + count * 0.2)
                    : IronColors.surfaceElevated,
                borderRadius: BorderRadius.circular(8),
              ),
              child: Center(
                child: Text('$count',
                    style: const TextStyle(fontWeight: FontWeight.bold)),
              ),
            ),
            const SizedBox(height: 4),
            Text(w['label'] as String,
                style: Theme.of(context).textTheme.bodySmall),
          ],
        );
      }).toList(),
    );
  }

  Widget _buildPersonalRecords(BuildContext context) {
    // Find max weight per exercise
    final maxWeights = <String, double>{};
    for (final session in _sessions) {
      for (final ex in session.exercises) {
        if (ex.weightKg != null && ex.weightKg! > 0) {
          final currentMax = maxWeights[ex.exerciseId] ?? 0;
          if (ex.weightKg! > currentMax) {
            maxWeights[ex.exerciseId] = ex.weightKg!;
          }
        }
      }
    }

    if (maxWeights.isEmpty) {
      return const SizedBox(
          height: 100, child: Center(child: Text('Sem recordes')));
    }

    return Column(
      children: maxWeights.entries.take(5).map((e) {
        final exercise = _exercises.firstWhere(
          (ex) => ex.id == e.key,
          orElse: () =>
              Exercise(id: '', name: 'Exercício', createdAt: DateTime(2000)),
        );
        return ListTile(
          leading: const Icon(Icons.emoji_events, color: IronColors.warning),
          title: Text(exercise.name),
          trailing: Text('${e.value.toStringAsFixed(1)} kg',
              style: const TextStyle(fontWeight: FontWeight.bold)),
        );
      }).toList(),
    );
  }

  Future<void> _exportCsv() async {
    try {
      final branding = ref.read(runtimeBrandingProvider);
      final slug = BrandingView.resolveAppSlug(branding);
      final csvContent = CsvExportService.detailedSessionsToCsv(_sessions);
      await CsvExportService.exportAndShare(
        csvContent,
        '${slug}_export.csv',
      );
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Erro ao exportar: $e')),
        );
      }
    }
  }

  int _getWeekNumber(DateTime date) {
    final firstDayOfYear = DateTime(date.year, 1, 1);
    final daysSinceFirstDay = date.difference(firstDayOfYear).inDays;
    return (daysSinceFirstDay / 7).floor();
  }

  Color _getMuscleGroupColor(String mgId) {
    switch (mgId) {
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
        return IronColors.textTertiary;
    }
  }
}
