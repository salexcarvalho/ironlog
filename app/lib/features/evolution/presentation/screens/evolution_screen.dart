import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../core/utils/unit_conversion.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../../premium/domain/repositories/premium_repository.dart';
import '../../../premium/presentation/acesso_premium.dart';
import '../../../workouts/domain/entities/exercise.dart';

/// Evolution screen — progress chart for a selected exercise.
class EvolutionScreen extends ConsumerStatefulWidget {
  const EvolutionScreen({super.key});

  @override
  ConsumerState<EvolutionScreen> createState() => _EvolutionScreenState();
}

class _EvolutionScreenState extends ConsumerState<EvolutionScreen> {
  String? _selectedExerciseId;
  List<Exercise> _exercises = [];
  EvolutionPeriod _period = EvolutionPeriod.days90;
  bool _isLoading = true;
  String? _error;

  // Chart data: list of (weight, date) points
  List<_DataPoint> _chartData = [];

  String _unitSystem = 'kg';

  // Exercises that have actual workout history (for visual highlight in dropdown)
  Set<String> _exercisesWithHistory = {};

  /// O exercício que o plano gratuito acompanha: o mais treinado.
  ///
  /// `FR-054` dá um exercício ao gratuito. Escolher qual pela quantidade de
  /// séries registradas é o que não exige decisão de ninguém — é o que a pessoa
  /// mais treina, e a tela já o usava como seleção inicial.
  String? _exercicioLiberado;

  @override
  void initState() {
    super.initState();
    _loadUnitSystem();
    _loadData();
  }

  Future<void> _loadUnitSystem() async {
    try {
      final profileRepo = ref.read(userProfileRepositoryProvider);
      final profile = await profileRepo.getProfile();
      if (mounted) {
        setState(() => _unitSystem = profile?.unitSystem ?? 'kg');
      }
    } catch (_) {}
  }

  Future<void> _loadData() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final exerciseRepo = ref.read(exerciseRepositoryProvider);
      final sessionRepo = ref.read(workoutSessionRepositoryProvider);
      final exercises = await exerciseRepo.getAllExercises();

      // Count sessions per exercise to find most-trained & exercises with history
      final allSessions = await sessionRepo.getHistory();
      final exerciseCounts = <String, int>{};
      for (final session in allSessions) {
        for (final se in session.exercises) {
          if (se.weightKg != null && se.weightKg! > 0) {
            exerciseCounts[se.exerciseId] =
                (exerciseCounts[se.exerciseId] ?? 0) + 1;
          }
        }
      }

      // Find exercise with most entries as default selection
      String? bestId;
      var bestCount = 0;
      for (final entry in exerciseCounts.entries) {
        if (entry.value > bestCount) {
          bestCount = entry.value;
          bestId = entry.key;
        }
      }

      final liberado = bestId ?? (exercises.isNotEmpty ? exercises.first.id : null);

      setState(() {
        _exercises = exercises;
        _exercisesWithHistory = exerciseCounts.keys.toSet();
        _exercicioLiberado = liberado;
        _selectedExerciseId = liberado;
        _isLoading = false;
        _error = null;
      });

      // Load chart data for pre-selected exercise
      if (_selectedExerciseId != null) {
        await _loadChartData();
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _error = 'Não foi possível carregar a evolução.';
      });
    }
  }

  Future<void> _loadChartData() async {
    if (_selectedExerciseId == null) return;

    // Query actual workout history for this exercise
    try {
      final sessionRepo = ref.read(workoutSessionRepositoryProvider);
      final allSessions = await sessionRepo.getHistory();

      final dataPoints = <_DataPoint>[];

      for (final session in allSessions) {
        for (final sessionEx in session.exercises) {
          if (sessionEx.exerciseId == _selectedExerciseId &&
              sessionEx.weightKg != null &&
              sessionEx.weightKg! > 0) {
            dataPoints.add(_DataPoint(
              date: session.startedAt,
              weight: sessionEx.weightKg!,
            ));
          }
        }
      }

      // Sort by date ascending
      dataPoints.sort((a, b) => a.date.compareTo(b.date));

      // Take most recent entry per day (in case of multiple sets)
      final byDay = <String, _DataPoint>{};
      for (final dp in dataPoints) {
        final dayKey = '${dp.date.year}-${dp.date.month}-${dp.date.day}';
        if (!byDay.containsKey(dayKey) || dp.weight > byDay[dayKey]!.weight) {
          byDay[dayKey] = dp;
        }
      }

      _chartData = byDay.values.toList()
        ..sort((a, b) => a.date.compareTo(b.date));
    } catch (e) {
      // Fallback to empty
      _chartData = [];
    }

    setState(() {});
  }

  List<_DataPoint> get _filteredData {
    final now = DateTime.now();
    switch (_period) {
      case EvolutionPeriod.days30:
        return _chartData
            .where((d) => now.difference(d.date).inDays <= 30)
            .toList();
      case EvolutionPeriod.days90:
        return _chartData
            .where((d) => now.difference(d.date).inDays <= 90)
            .toList();
      case EvolutionPeriod.year1:
        return _chartData
            .where((d) => now.difference(d.date).inDays <= 365)
            .toList();
      case EvolutionPeriod.all:
        return _chartData;
    }
  }

  double get _startWeight =>
      _filteredData.isEmpty ? 0 : _filteredData.first.weight;
  double get _currentWeight =>
      _filteredData.isEmpty ? 0 : _filteredData.last.weight;
  double get _maxWeight =>
      _chartData.fold<double>(0, (max, d) => d.weight > max ? d.weight : max);

  String get _startWeightLabel => formatWeight(_startWeight, _unitSystem);
  String get _currentWeightLabel => formatWeight(_currentWeight, _unitSystem);
  String get _maxWeightLabel => formatWeight(_maxWeight, _unitSystem);
  double get _progressPct => _startWeight > 0
      ? ((_currentWeight - _startWeight) / _startWeight) * 100
      : 0;

  @override
  Widget build(BuildContext context) {
    final data = _filteredData;

    return Scaffold(
      appBar: AppBar(title: const Text('Evolução')),
      body: _isLoading
          ? const AsyncLoadingView(
              topSpacing: 140,
              message: 'Carregando evolução...',
            )
          : _error != null
              ? Padding(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: AsyncErrorView(
                    message: _error!,
                    onRetry: _loadData,
                  ),
                )
              : Column(
                  children: [
                    // ── Exercise Selector ──
                    Padding(
                      padding: const EdgeInsets.all(IronSpacing.md),
                      child: DropdownButtonFormField<String>(
                        initialValue: _selectedExerciseId,
                        decoration: const InputDecoration(
                          labelText: 'Exercício',
                          contentPadding:
                              EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                        ),
                        items: _exercises.map((e) {
                          final hasHistory =
                              _exercisesWithHistory.contains(e.id);
                          return DropdownMenuItem(
                            value: e.id,
                            child: Row(
                              children: [
                                if (hasHistory) ...[
                                  const Icon(
                                    Icons.show_chart,
                                    size: 14,
                                    color: IronColors.orange,
                                  ),
                                  const SizedBox(width: 6),
                                ],
                                Flexible(child: Text(e.name)),
                              ],
                            ),
                          );
                        }).toList(),
                        onChanged: (v) async {
                          // `FR-054` — o plano gratuito acompanha um exercício.
                          // `evolution_unlimited` existia na lista de recursos e
                          // nenhuma tela o consultava: trocar de exercício era
                          // livre para todo mundo.
                          if (v != _exercicioLiberado &&
                              !temAcessoPremium(
                                ref,
                                PremiumFeatureCodes.evolutionUnlimited,
                              )) {
                            ofertarPremium(
                              context,
                              'O plano gratuito acompanha '
                              '${LimitesDoPlanoGratuito.exerciciosNaEvolucao} exercício. '
                              'Assine para ver a evolução de todos.',
                            );
                            return;
                          }
                          setState(() => _selectedExerciseId = v);
                          await _loadChartData();
                        },
                      ),
                    ),

                    // ── Period Selector ──
                    Padding(
                      padding: const EdgeInsets.symmetric(
                          horizontal: IronSpacing.md),
                      child: SegmentedButton<EvolutionPeriod>(
                        segments: const [
                          ButtonSegment(
                              value: EvolutionPeriod.days30,
                              label: Text('30d')),
                          ButtonSegment(
                              value: EvolutionPeriod.days90,
                              label: Text('90d')),
                          ButtonSegment(
                              value: EvolutionPeriod.year1, label: Text('1a')),
                          ButtonSegment(
                              value: EvolutionPeriod.all, label: Text('Tudo')),
                        ],
                        selected: {_period},
                        onSelectionChanged: (s) =>
                            setState(() => _period = s.first),
                      ),
                    ),

                    const SizedBox(height: IronSpacing.md),

                    // ── Summary ──
                    Padding(
                      padding: const EdgeInsets.symmetric(
                          horizontal: IronSpacing.md),
                      child: Row(
                        children: [
                          Expanded(
                              child: _buildSummaryCard(
                                  'Inicial', _startWeightLabel)),
                          const SizedBox(width: IronSpacing.sm),
                          Expanded(
                              child: _buildSummaryCard(
                                  'Atual', _currentWeightLabel)),
                          const SizedBox(width: IronSpacing.sm),
                          Expanded(
                              child: _buildSummaryCard('PR', _maxWeightLabel)),
                          const SizedBox(width: IronSpacing.sm),
                          Expanded(
                            child: _buildSummaryCard(
                              'Progresso',
                              '${_progressPct >= 0 ? '+' : ''}${_progressPct.toStringAsFixed(1)}%',
                              color: _progressPct >= 0
                                  ? IronColors.success
                                  : IronColors.error,
                            ),
                          ),
                        ],
                      ),
                    ),

                    const SizedBox(height: IronSpacing.md),

                    // ── Chart ─
                    Expanded(
                      child: Padding(
                        padding: const EdgeInsets.all(IronSpacing.md),
                        child: data.isEmpty
                            ? const AsyncEmptyView(
                                icon: Icons.insert_chart_outlined,
                                title: 'Sem dados para este período',
                                subtitle:
                                    'Conclua treinos com carga para visualizar seu progresso no gráfico.',
                              )
                            : LineChart(
                                LineChartData(
                                  gridData: FlGridData(
                                    horizontalInterval: 10,
                                    getDrawingHorizontalLine: (value) {
                                      return FlLine(
                                          color: IronColors.border
                                              .withValues(alpha: 0.3),
                                          strokeWidth: 1);
                                    },
                                    getDrawingVerticalLine: (value) {
                                      return FlLine(
                                          color: IronColors.border
                                              .withValues(alpha: 0.3),
                                          strokeWidth: 1);
                                    },
                                  ),
                                  titlesData: FlTitlesData(
                                    leftTitles: AxisTitles(
                                      sideTitles: SideTitles(
                                        showTitles: true,
                                        reservedSize: 40,
                                        interval: 10,
                                        getTitlesWidget: (value, meta) {
                                          return Text(
                                            formatWeight(value, _unitSystem),
                                            style: const TextStyle(
                                                fontSize: 10,
                                                color: IronColors.textTertiary),
                                          );
                                        },
                                      ),
                                    ),
                                    bottomTitles: AxisTitles(
                                      sideTitles: SideTitles(
                                        showTitles: true,
                                        interval:
                                            (data.length / 4).ceil().toDouble(),
                                        getTitlesWidget: (value, meta) {
                                          if (value.toInt() >= data.length) {
                                            return const Text('');
                                          }
                                          final date = data[value.toInt()].date;
                                          return Text(
                                            '${date.day}/${date.month}',
                                            style: const TextStyle(
                                                fontSize: 10,
                                                color: IronColors.textTertiary),
                                          );
                                        },
                                      ),
                                    ),
                                    topTitles: const AxisTitles(
                                        ),
                                    rightTitles: const AxisTitles(
                                        ),
                                  ),
                                  borderData: FlBorderData(show: false),
                                  minX: 0,
                                  maxX: (data.length - 1).toDouble(),
                                  minY: (_startWeight - 10)
                                      .clamp(0, _startWeight),
                                  maxY: _maxWeight + 5,
                                  lineBarsData: [
                                    LineChartBarData(
                                      spots: List.generate(
                                        data.length,
                                        (i) => FlSpot(
                                            i.toDouble(), data[i].weight),
                                      ),
                                      isCurved: true,
                                      color: IronColors.orange,
                                      barWidth: 3,
                                      dotData: FlDotData(
                                        getDotPainter:
                                            (spot, percent, barData, index) {
                                          return FlDotCirclePainter(
                                            radius: 4,
                                            color: index == data.length - 1
                                                ? IronColors.success
                                                : IronColors.orange,
                                            strokeWidth: 2,
                                            strokeColor: IronColors.surface,
                                          );
                                        },
                                      ),
                                      belowBarData: BarAreaData(
                                        show: true,
                                        color:
                                            IronColors.orange.withValues(alpha: 0.1),
                                      ),
                                    ),
                                  ],
                                  lineTouchData: LineTouchData(
                                    touchTooltipData: LineTouchTooltipData(
                                      getTooltipColor: (_) =>
                                          IronColors.surfaceElevated,
                                      getTooltipItems: (touchedSpots) {
                                        return touchedSpots.map((spot) {
                                          final dataPoint =
                                              data[spot.x.toInt()];
                                          return LineTooltipItem(
                                            formatWeight(
                                                dataPoint.weight, _unitSystem),
                                            const TextStyle(
                                                color: IronColors.textPrimary,
                                                fontSize: 12),
                                          );
                                        }).toList();
                                      },
                                    ),
                                  ),
                                ),
                              ),
                      ),
                    ),
                  ],
                ),
    );
  }

  Widget _buildSummaryCard(String label, String value, {Color? color}) {
    return Container(
      padding: const EdgeInsets.all(IronSpacing.sm),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        children: [
          Text(label, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 2),
          Text(
            value,
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  color: color ?? IronColors.textPrimary,
                  fontWeight: FontWeight.bold,
                ),
          ),
        ],
      ),
    );
  }
}

enum EvolutionPeriod { days30, days90, year1, all }

class _DataPoint {

  const _DataPoint({required this.date, required this.weight});
  final DateTime date;
  final double weight;
}
