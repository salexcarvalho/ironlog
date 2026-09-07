import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../../premium/domain/repositories/premium_repository.dart';
import '../../../premium/presentation/acesso_premium.dart';
import '../../../workouts/domain/entities/exercise.dart';
import '../../../workouts/domain/entities/workout_session.dart';
import '../../domain/services/history_filter_service.dart';
import 'workout_detail_screen.dart';

/// Workout History screen — list sessions by week/month/all with advanced filters.
class HistoryScreen extends ConsumerStatefulWidget {
  const HistoryScreen({super.key});

  @override
  ConsumerState<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends ConsumerState<HistoryScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;
  HistoryPeriod _period = HistoryPeriod.week;
  String? _selectedMuscleGroup;
  String? _selectedExerciseId;
  DateTime? _customFrom;
  DateTime? _customTo;

  List<WorkoutSession> _sessions = [];
  List<Exercise> _allExercises = [];
  bool _isLoading = true;
  String? _error;
  bool _showFilters = false;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
    _loadData();
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final sessionRepo = ref.read(workoutSessionRepositoryProvider);
      final exerciseRepo = ref.read(exerciseRepositoryProvider);

      final now = DateTime.now();
      DateTime? from;

      switch (_period) {
        case HistoryPeriod.week:
          from = now.subtract(const Duration(days: 7));
          break;
        case HistoryPeriod.month:
          from = now.subtract(const Duration(days: 30));
          break;
        case HistoryPeriod.all:
          // Rede de segurança: se o período "tudo" chegar aqui sem assinatura —
          // estado restaurado, atalho novo — o corte de 30 dias vale mesmo
          // assim. A oferta na aba é a porta; esta é a tranca.
          from = temAcessoPremium(ref, PremiumFeatureCodes.historyUnlimited)
              ? null
              : now.subtract(
                  const Duration(days: LimitesDoPlanoGratuito.diasDeHistorico),
                );
          break;
      }

      final sessions = await sessionRepo.getHistory(from: from);
      final exercises = await exerciseRepo.getAllExercises();

      setState(() {
        _sessions = sessions;
        _allExercises = exercises;
        _isLoading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _error = 'Não foi possível carregar o histórico.';
      });
    }
  }

  Future<void> _loadSessions() async {
    await _loadData();
  }

  /// Filter sessions by selected muscle group and exercise.
  List<WorkoutSession> get _filteredSessions {
    return HistoryFilterService.apply(
      sessions: _sessions,
      allExercises: _allExercises,
      muscleGroupId: _selectedMuscleGroup,
      exerciseId: _selectedExerciseId,
      from: _customFrom,
      to: _customTo,
    );
  }

  /// Check if any advanced filters are active.
  bool get _hasActiveFilters {
    return _selectedMuscleGroup != null ||
        _selectedExerciseId != null ||
        _customFrom != null ||
        _customTo != null;
  }

  /// Reset all filters.
  void _resetFilters() {
    setState(() {
      _selectedMuscleGroup = null;
      _selectedExerciseId = null;
      _customFrom = null;
      _customTo = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    final displayedSessions = _filteredSessions;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Histórico'),
        actions: [
          IconButton(
            icon: Icon(
              _showFilters ? Icons.filter_alt_off : Icons.filter_alt_outlined,
            ),
            tooltip: _showFilters ? 'Ocultar filtros' : 'Mostrar filtros',
            onPressed: () => setState(() => _showFilters = !_showFilters),
          ),
          if (_hasActiveFilters)
            IconButton(
              icon: const Icon(Icons.clear_all),
              tooltip: 'Limpar filtros',
              onPressed: _resetFilters,
            ),
        ],
        bottom: TabBar(
          controller: _tabController,
          onTap: (index) {
            final destino = HistoryPeriod.values[index];
            // `FR-044` — o plano gratuito enxerga os últimos 30 dias. A aba
            // "Tudo" trazia o histórico inteiro para qualquer um:
            // `history_unlimited` existia na lista de recursos e nenhuma tela
            // o consultava.
            if (destino == HistoryPeriod.all &&
                !temAcessoPremium(ref, PremiumFeatureCodes.historyUnlimited)) {
              _tabController.index = HistoryPeriod.values.indexOf(_period);
              ofertarPremium(
                context,
                'O plano gratuito mostra os últimos '
                '${LimitesDoPlanoGratuito.diasDeHistorico} dias. '
                'Assine para ver o histórico inteiro.',
              );
              return;
            }
            setState(() {
              _period = destino;
            });
            _loadSessions();
          },
          tabs: const [
            Tab(text: 'Semana'),
            Tab(text: 'Mês'),
            Tab(text: 'Tudo'),
          ],
        ),
      ),
      body: _isLoading
          ? const AsyncLoadingView(
              topSpacing: 140,
              message: 'Carregando histórico...',
            )
          : _error != null
              ? Padding(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: AsyncErrorView(
                    message: _error!,
                    onRetry: _loadSessions,
                  ),
                )
              : Column(
                  children: [
                    if (_showFilters) _buildFiltersPanel(context),
                    Expanded(
                      child: displayedSessions.isEmpty
                          ? Padding(
                              padding: const EdgeInsets.all(IronSpacing.md),
                              child: AsyncEmptyView(
                                icon: Icons.history_outlined,
                                title: _hasActiveFilters
                                    ? 'Nenhum treino encontrado'
                                    : 'Nenhum treino registrado',
                                subtitle: _hasActiveFilters
                                    ? 'Ajuste ou limpe os filtros para ver mais resultados.'
                                    : 'Seus treinos aparecerão aqui conforme você concluir sessões.',
                                actionLabel:
                                    _hasActiveFilters ? 'Limpar filtros' : null,
                                onAction:
                                    _hasActiveFilters ? _resetFilters : null,
                              ),
                            )
                          : ListView.builder(
                              padding: const EdgeInsets.all(IronSpacing.md),
                              itemCount: displayedSessions.length,
                              itemBuilder: (context, index) {
                                final session = displayedSessions[index];
                                return Card(
                                  margin: const EdgeInsets.only(
                                      bottom: IronSpacing.md),
                                  child: ListTile(
                                    leading: CircleAvatar(
                                      backgroundColor:
                                          IronColors.orange.withValues(alpha: 0.2),
                                      child: const Icon(
                                        Icons.fitness_center,
                                        color: IronColors.orange,
                                      ),
                                    ),
                                    title: Text(session.name),
                                    subtitle:
                                        Text(_formatDate(session.startedAt)),
                                    trailing: Column(
                                      mainAxisAlignment:
                                          MainAxisAlignment.center,
                                      crossAxisAlignment:
                                          CrossAxisAlignment.end,
                                      children: [
                                        Text(
                                          '${session.durationMinutes ?? 0} min',
                                          style: Theme.of(context)
                                              .textTheme
                                              .bodySmall,
                                        ),
                                        Text(
                                          '${session.exercises.length} ex.',
                                          style: Theme.of(context)
                                              .textTheme
                                              .bodySmall,
                                        ),
                                        Text(
                                          '${(session.totalVolumeKg / 1000).toStringAsFixed(1)}t',
                                          style: Theme.of(context)
                                              .textTheme
                                              .bodySmall,
                                        ),
                                      ],
                                    ),
                                    onTap: () =>
                                        _showSessionDetail(context, session),
                                  ),
                                );
                              },
                            ),
                    ),
                  ],
                ),
    );
  }

  Widget _buildFiltersPanel(BuildContext context) {
    return Container(
      margin: const EdgeInsets.fromLTRB(
        IronSpacing.md,
        IronSpacing.md,
        IronSpacing.md,
        0,
      ),
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        children: [
          DropdownButtonFormField<String?>(
            initialValue: _selectedMuscleGroup,
            decoration: const InputDecoration(labelText: 'Grupo muscular'),
            items: [
              const DropdownMenuItem<String?>(
                child: Text('Todos'),
              ),
              ..._allExercises
                  .map((e) => e.muscleGroupId)
                  .whereType<String>()
                  .toSet()
                  .map(
                    (group) => DropdownMenuItem<String?>(
                      value: group,
                      child: Text(group),
                    ),
                  ),
            ],
            onChanged: (value) => setState(() => _selectedMuscleGroup = value),
          ),
          const SizedBox(height: IronSpacing.sm),
          DropdownButtonFormField<String?>(
            initialValue: _selectedExerciseId,
            decoration: const InputDecoration(labelText: 'Exercício'),
            items: [
              const DropdownMenuItem<String?>(
                child: Text('Todos'),
              ),
              ..._allExercises.map(
                (exercise) => DropdownMenuItem<String?>(
                  value: exercise.id,
                  child: Text(exercise.name),
                ),
              ),
            ],
            onChanged: (value) => setState(() => _selectedExerciseId = value),
          ),
          const SizedBox(height: IronSpacing.sm),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  icon: const Icon(Icons.date_range),
                  label: Text(
                    _customFrom == null
                        ? 'Data inicial'
                        : 'De: ${_formatDate(_customFrom!)}',
                  ),
                  onPressed: () async {
                    final picked = await showDatePicker(
                      context: context,
                      initialDate: _customFrom ?? DateTime.now(),
                      firstDate: DateTime(2020),
                      lastDate: DateTime.now(),
                    );
                    if (picked != null) {
                      setState(() => _customFrom = picked);
                    }
                  },
                ),
              ),
              const SizedBox(width: IronSpacing.sm),
              Expanded(
                child: OutlinedButton.icon(
                  icon: const Icon(Icons.date_range),
                  label: Text(
                    _customTo == null
                        ? 'Data final'
                        : 'Até: ${_formatDate(_customTo!)}',
                  ),
                  onPressed: () async {
                    final picked = await showDatePicker(
                      context: context,
                      initialDate: _customTo ?? DateTime.now(),
                      firstDate: DateTime(2020),
                      lastDate: DateTime.now(),
                    );
                    if (picked != null) {
                      setState(() => _customTo = picked);
                    }
                  },
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  String _formatDate(DateTime date) {
    final now = DateTime.now();
    final diff = now.difference(date).inDays;
    if (diff == 0) return 'Hoje';
    if (diff == 1) return 'Ontem';
    if (diff < 7) return '$diff dias atrás';
    return '${date.day}/${date.month}/${date.year}';
  }

  void _showSessionDetail(BuildContext context, WorkoutSession session) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (context) => WorkoutDetailScreen(session: session),
      ),
    );
  }
}

enum HistoryPeriod { week, month, all }
