import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:fl_chart/fl_chart.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../shared/di/providers.dart';
import '../../../workouts/domain/entities/workout_session.dart';
import '../../../workouts/domain/entities/exercise.dart';

/// Weekly volume chart showing total kg lifted per week.
class WeeklyVolumeChart extends ConsumerStatefulWidget {
  const WeeklyVolumeChart({super.key});

  @override
  ConsumerState<WeeklyVolumeChart> createState() => _WeeklyVolumeChartState();
}

class _WeeklyVolumeChartState extends ConsumerState<WeeklyVolumeChart> {
  List<_WeeklyData> _weeklyData = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    setState(() => _isLoading = true);

    try {
      final sessionRepo = ref.read(workoutSessionRepositoryProvider);
      final now = DateTime.now();
      final eightWeeksAgo = now.subtract(const Duration(days: 56));

      final sessions = await sessionRepo.getHistory(from: eightWeeksAgo);

      // Group by week
      final weeklyMap = <int, double>{};
      for (final session in sessions) {
        final weekNumber = _getWeekNumber(session.startedAt);
        weeklyMap[weekNumber] = (weeklyMap[weekNumber] ?? 0) + session.totalVolumeKg;
      }

      // Fill in missing weeks
      final data = <_WeeklyData>[];
      for (int i = 6; i >= 0; i--) {
        final weekDate = now.subtract(Duration(days: i * 7));
        final weekNum = _getWeekNumber(weekDate);
        data.add(_WeeklyData(
          weekLabel: _formatWeekLabel(weekDate),
          volume: weeklyMap[weekNum] ?? 0,
        ));
      }

      setState(() {
        _weeklyData = data;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
    }
  }

  int _getWeekNumber(DateTime date) {
    final firstDayOfYear = DateTime(date.year, 1, 1);
    final daysSinceFirstDay = date.difference(firstDayOfYear).inDays;
    return (daysSinceFirstDay / 7).floor();
  }

  String _formatWeekLabel(DateTime date) {
    return '${date.day}/${date.month}';
  }

  @override
  Widget build(BuildContext context) {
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
          Text(
            'Volume Semanal',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: IronSpacing.md),
          if (_isLoading)
            const SizedBox(
              height: 200,
              child: Center(child: CircularProgressIndicator()),
            )
          else if (_weeklyData.isEmpty)
            SizedBox(
              height: 200,
              child: Center(
                child: Text(
                  'Sem dados de treino',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ),
            )
          else
            SizedBox(
              height: 200,
              child: BarChart(
                BarChartData(
                  gridData: FlGridData(show: false),
                  titlesData: FlTitlesData(
                    show: true,
                    bottomTitles: AxisTitles(
                      sideTitles: SideTitles(
                        showTitles: true,
                        getTitlesWidget: (value, meta) {
                          if (value.toInt() >= _weeklyData.length) {
                            return const Text('');
                          }
                          return Text(
                            _weeklyData[value.toInt()].weekLabel,
                            style: const TextStyle(
                              fontSize: 10,
                              color: IronColors.textTertiary,
                            ),
                          );
                        },
                      ),
                    ),
                    leftTitles: AxisTitles(
                      sideTitles: SideTitles(
                        showTitles: true,
                        reservedSize: 50,
                        getTitlesWidget: (value, meta) {
                          return Text(
                            '${(value / 1000).toStringAsFixed(0)}t',
                            style: const TextStyle(
                              fontSize: 10,
                              color: IronColors.textTertiary,
                            ),
                          );
                        },
                      ),
                    ),
                    topTitles: const AxisTitles(
                      sideTitles: SideTitles(showTitles: false),
                    ),
                    rightTitles: const AxisTitles(
                      sideTitles: SideTitles(showTitles: false),
                    ),
                  ),
                  borderData: FlBorderData(show: false),
                  barGroups: _weeklyData
                      .asMap()
                      .entries
                      .map(
                        (e) => BarChartGroupData(
                          x: e.key,
                          barRods: [
                            BarChartRodData(
                              toY: e.value.volume > 0 ? e.value.volume : 0,
                              color: e.value.volume > 0
                                  ? IronColors.orange
                                  : IronColors.border,
                              width: 16,
                              borderRadius: const BorderRadius.only(
                                topLeft: Radius.circular(4),
                                topRight: Radius.circular(4),
                              ),
                            ),
                          ],
                        ),
                      )
                      .toList(),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _WeeklyData {
  final String weekLabel;
  final double volume;

  const _WeeklyData({required this.weekLabel, required this.volume});
}
