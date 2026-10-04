import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../core/services/cloud_backup_service.dart';
import '../../../../core/utils/unit_conversion.dart';
import '../../../../shared/di/providers.dart';
import '../../../community/presentation/screens/workout_share_screen.dart';
import '../../domain/entities/workout_session.dart';
import '../../domain/entities/workout_template.dart';

/// Active Workout screen — timer, exercise logging, finish/cancel.
class ActiveWorkoutScreen extends ConsumerStatefulWidget {

  const ActiveWorkoutScreen({required this.template, super.key});
  final WorkoutTemplate template;

  @override
  ConsumerState<ActiveWorkoutScreen> createState() => _ActiveWorkoutScreenState();
}

class _ActiveWorkoutScreenState extends ConsumerState<ActiveWorkoutScreen> {
  Timer? _timer;
  int _elapsedSeconds = 0;
  bool _isPaused = false;
  bool _isSaving = false;

  List<_ExerciseLog> _exerciseLogs = [];
  int _completedCount = 0;
  String _unitSystem = 'kg';
  String? _lastSavedSessionId; // stored after finishWorkout succeeds

  @override
  void initState() {
    super.initState();
    _loadUnitSystem();
    _initializeExercises();
    _startTimer();
  }

  Future<void> _loadUnitSystem() async {
    try {
      final profileRepo = ref.read(userProfileRepositoryProvider);
      final profile = await profileRepo.getProfile();
      if (mounted) {
        setState(() => _unitSystem = profile?.unitSystem ?? 'kg');
      }
    } catch (_) {
      // Default to kg
    }
  }

  void _initializeExercises() {
    _exerciseLogs = widget.template.exercises.map((ex) {
      return _ExerciseLog(
        exerciseId: ex.exerciseId,
        name: '', // resolved in _loadExerciseNames
        weight: ex.defaultWeightKg ?? 0,
        reps: ex.defaultReps ?? 12,
        sets: ex.defaultSets ?? 3,
      );
    }).toList();
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  void _startTimer() {
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!_isPaused) {
        setState(() => _elapsedSeconds++);
      }
    });
  }

  String get _formattedTime {
    final minutes = _elapsedSeconds ~/ 60;
    final seconds = _elapsedSeconds % 60;
    return '${minutes.toString().padLeft(2, '0')}:${seconds.toString().padLeft(2, '0')}';
  }

  double get _progress {
    return _exerciseLogs.isEmpty ? 0 : _completedCount / _exerciseLogs.length;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            // Timer bar
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(IronSpacing.md),
              color: IronColors.surface,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  IconButton(
                    icon: const Icon(Icons.arrow_back),
                    onPressed: _confirmCancel,
                  ),
                  Column(
                    children: [
                      Text(
                        _formattedTime,
                        style:
                            Theme.of(context).textTheme.displayLarge?.copyWith(
                                  fontFamily: 'monospace',
                                  color: _isPaused
                                      ? IronColors.textTertiary
                                      : IronColors.orange,
                                ),
                      ),
                      Text(
                        _isPaused ? 'PAUSADO' : widget.template.name,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                  IconButton(
                    icon: Icon(_isPaused
                        ? Icons.play_arrow
                        : Icons.pause),
                    onPressed: () =>
                        setState(() => _isPaused = !_isPaused),
                  ),
                ],
              ),
            ),

            // Progress bar
            LinearProgressIndicator(
              value: _progress,
              backgroundColor: IronColors.border,
              valueColor: const AlwaysStoppedAnimation(IronColors.orange),
              minHeight: 4,
            ),

            Padding(
              padding: const EdgeInsets.symmetric(
                  horizontal: IronSpacing.md, vertical: IronSpacing.sm),
              child: Text(
                '$_completedCount de ${_exerciseLogs.length} exercícios',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ),

            // ── Exercise List ──
            Expanded(
              child: ListView.builder(
                padding: const EdgeInsets.all(IronSpacing.md),
                itemCount: _exerciseLogs.length,
                itemBuilder: (context, index) {
                  final log = _exerciseLogs[index];
                  final isCompleted = log.isCompleted;

                  return Card(
                    margin: const EdgeInsets.only(bottom: IronSpacing.md),
                    color: isCompleted
                        ? IronColors.success.withValues(alpha: 0.1)
                        : IronColors.surfaceCard,
                    child: ExpansionTile(
                      leading: CircleAvatar(
                        backgroundColor: isCompleted
                            ? IronColors.success
                            : IronColors.orange.withValues(alpha: 0.2),
                        child: Icon(
                          isCompleted ? Icons.check : Icons.fitness_center,
                          color:
                              isCompleted ? Colors.white : IronColors.orange,
                          size: 20,
                        ),
                      ),
                      title: Text(
                        log.name.isEmpty
                            ? 'Exercício ${index + 1}'
                            : log.name,
                        style: TextStyle(
                          decoration:
                              isCompleted ? TextDecoration.lineThrough : null,
                        ),
                      ),
                      subtitle: Text('${log.sets} séries × ${log.reps} reps'),
                      trailing: isCompleted
                          ? const Icon(Icons.check_circle,
                              color: IronColors.success)
                          : null,
                      children: [
                        Padding(
                          padding: const EdgeInsets.all(IronSpacing.md),
                          child: Row(
                            children: [
                              Expanded(
                                  child: _buildInput(
                                      'Peso ($_unitSystem)',
                                      formatWeight(log.weight, _unitSystem), (v) {
                                setState(() {
                                  _exerciseLogs[index] = log.copyWith(
                                      weight: parseWeightToKg(v, _unitSystem));
                                });
                              })),
                              const SizedBox(width: IronSpacing.sm),
                              Expanded(
                                  child: _buildInput('Reps', '${log.reps}',
                                      (v) {
                                setState(() {
                                  _exerciseLogs[index] =
                                      log.copyWith(reps: int.tryParse(v));
                                });
                              })),
                              const SizedBox(width: IronSpacing.sm),
                              Expanded(
                                  child: _buildInput('Sets', '${log.sets}',
                                      (v) {
                                setState(() {
                                  _exerciseLogs[index] =
                                      log.copyWith(sets: int.tryParse(v));
                                });
                              })),
                            ],
                          ),
                        ),
                        // `PDR.md` FR-033 pede nota por exercício, texto livre
                        // e opcional. Entidade, coluna no banco, repositório e a
                        // tela de detalhe (que já exibe `exercise.notes`) sempre
                        // existiram — faltava por onde escrever.
                        Padding(
                          padding: const EdgeInsets.symmetric(
                              horizontal: IronSpacing.md),
                          child: TextFormField(
                            initialValue: log.notes ?? '',
                            maxLines: 2,
                            textCapitalization: TextCapitalization.sentences,
                            decoration: const InputDecoration(
                              labelText: 'Nota (opcional)',
                              hintText: 'Como foi? Dor, carga, execução...',
                              isDense: true,
                            ),
                            onChanged: (valor) {
                              final limpo = valor.trim();
                              setState(() {
                                _exerciseLogs[index] = log.copyWith(
                                  notes: limpo.isEmpty ? null : limpo,
                                );
                              });
                            },
                          ),
                        ),
                        const SizedBox(height: IronSpacing.sm),
                        Padding(
                          padding: const EdgeInsets.symmetric(
                              horizontal: IronSpacing.md),
                          child: Row(
                            children: [
                              Expanded(
                                child: OutlinedButton.icon(
                                  onPressed: () {
                                    setState(() {
                                      _exerciseLogs[index] =
                                          log.copyWith(isCompleted: true);
                                      _completedCount = _exerciseLogs
                                          .where((e) => e.isCompleted)
                                          .length;
                                    });
                                  },
                                  icon: const Icon(Icons.check, size: 18),
                                  label: const Text('Concluir'),
                                  style: OutlinedButton.styleFrom(
                                    foregroundColor: IronColors.success,
                                  ),
                                ),
                              ),
                              const SizedBox(width: IronSpacing.sm),
                              IconButton(
                                icon: const Icon(Icons.block),
                                color: IronColors.textTertiary,
                                tooltip: 'Pular',
                                onPressed: () {
                                  setState(() {
                                    _exerciseLogs[index] = log.copyWith(
                                      isCompleted: true,
                                      skipped: true,
                                    );
                                    _completedCount = _exerciseLogs
                                        .where((e) => e.isCompleted)
                                        .length;
                                  });
                                },
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: IronSpacing.sm),
                      ],
                    ),
                  );
                },
              ),
            ),

            // ── Finish Button ──
            Padding(
              padding: const EdgeInsets.all(IronSpacing.md),
              child: Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: _isSaving ? null : _confirmCancel,
                      icon: const Icon(Icons.cancel_outlined),
                      label: const Text('Cancelar'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: IronColors.error,
                        side: const BorderSide(color: IronColors.error),
                      ),
                    ),
                  ),
                  const SizedBox(width: IronSpacing.md),
                  Expanded(
                    flex: 2,
                    child: ElevatedButton.icon(
                      onPressed: _completedCount > 0 && !_isSaving
                          ? _finishWorkout
                          : null,
                      icon: _isSaving
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(
                                  strokeWidth: 2, color: Colors.white))
                          : const Icon(Icons.check_circle),
                      label: Text(
                          'Finalizar ($_completedCount/${_exerciseLogs.length})'),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildInput(String label, String value, Function(String) onChanged) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: Theme.of(context).textTheme.bodySmall),
        const SizedBox(height: 4),
        TextFormField(
          initialValue: value,
          textAlign: TextAlign.center,
          keyboardType:
              const TextInputType.numberWithOptions(decimal: true),
          decoration: const InputDecoration(
            contentPadding: EdgeInsets.symmetric(horizontal: 8, vertical: 8),
            isDense: true,
          ),
          onChanged: onChanged,
        ),
      ],
    );
  }

  void _confirmCancel() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Cancelar treino?'),
        content: const Text('Todo progresso será perdido e os dados não serão salvos.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Continuar treino'),
          ),
          TextButton(
            onPressed: () {
              _timer?.cancel();
              Navigator.of(context).pop(); // dialog
              Navigator.of(context).pop(); // screen - discard all data
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('Treino cancelado. Nenhum dado foi salvo.'),
                  backgroundColor: IronColors.warning,
                ),
              );
            },
            style: TextButton.styleFrom(foregroundColor: IronColors.error),
            child: const Text('Cancelar e descartar'),
          ),
        ],
      ),
    );
  }

  Future<void> _finishWorkout() async {
    setState(() => _isSaving = true);
    _timer?.cancel();

    try {
      final sessionRepo = ref.read(workoutSessionRepositoryProvider);
      final gamificationRepo = ref.read(gamificationRepositoryProvider);

      // Build session exercises
      final sessionExercises = _exerciseLogs.asMap().entries.map((e) {
        return SessionExercise(
          id: const Uuid().v4(),
          sessionId: '', // will be set by repository
          exerciseId: e.value.exerciseId,
          weightKg: e.value.weight,
          reps: e.value.reps,
          sets: e.value.sets,
          orderIndex: e.key,
          notes: e.value.notes,
        );
      }).toList();

      // Create session
      final sessionResult = await sessionRepo.createSession(
        name: widget.template.name,
        templateId: widget.template.id,
        exercises: sessionExercises,
      );

      await sessionResult.fold(
        (failure) async {
          // Save failed, but still finish locally
        },
        (session) async {
          // Finish the session (calculate duration, volume)
          await sessionRepo.finishSession(session.id);
          _lastSavedSessionId = session.id;

          // Update streak
          await gamificationRepo.updateStreak(DateTime.now());

          // Award XP
          await gamificationRepo.addXP(50); // base XP

          // Check achievements
          await gamificationRepo.checkAndUnlockAchievements(session);

          // Sobe o treino recém-salvo. Sem esta chamada o `push` do
          // `CloudSyncService` não tinha nenhum chamador: o treino ficava só no
          // aparelho e uma restauração em outro celular vinha vazia.
          //
          // Sem `await` de propósito: o treino já está gravado localmente e a
          // sessão pendente continua marcada para o próximo envio, então
          // esperar a rede só serviria para segurar a tela de resumo. Falha de
          // backup também não vira aviso — o usuário não pode fazer nada a
          // respeito e o dado dele não está em risco.
          //
          // O serviço é lido antes de soltar o futuro: `ref` não pode ser
          // tocado depois do `dispose`, e o `pop` logo abaixo descarta a tela.
          unawaited(_enviarParaNuvem(ref.read(cloudBackupServiceProvider)));
        },
      );

      if (mounted) {
        Navigator.of(context).pop(); // go back
        _showSummary();
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Erro ao salvar treino: $e')),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isSaving = false);
      }
    }
  }

  Future<void> _enviarParaNuvem(CloudBackupService backup) async {
    try {
      await backup.enviarPendentes();
    } catch (_) {
      // `enviarPendentes` já devolve o erro como `Left`; este catch é a rede de
      // segurança de um `unawaited`, onde uma exceção escapada derrubaria a
      // zona do app inteiro.
    }
  }

  void _showSummary() {
    final durationMin = _elapsedSeconds ~/ 60;
    final volume = _exerciseLogs.fold<double>(
        0, (sum, e) => sum + (e.weight * e.reps * e.sets));

    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Row(
          children: [
            Icon(Icons.celebration, color: IronColors.orange),
            SizedBox(width: 8),
            Text('Treino Concluído!'),
          ],
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            _buildSummaryRow('Duração', '$durationMin min'),
            _buildSummaryRow('Exercícios', '$_completedCount/${_exerciseLogs.length}'),
            _buildSummaryRow('Volume Total', '${volume.toStringAsFixed(0)} kg'),
            _buildSummaryRow('XP Ganho', '+50 XP'),
          ],
        ),
        actions: [
          OutlinedButton.icon(
            onPressed: () {
              Navigator.of(context).pop();
              if (_lastSavedSessionId != null) {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => WorkoutShareScreen(
                      workoutSessionId: _lastSavedSessionId!,
                      workoutName: widget.template.name,
                      totalVolumeKg: volume,
                      durationMinutes: durationMin,
                    ),
                  ),
                );
              }
            },
            icon: const Icon(Icons.share_outlined, size: 18),
            label: const Text('Compartilhar'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Concluir'),
          ),
        ],
      ),
    );
  }

  Widget _buildSummaryRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: const TextStyle(color: IronColors.textSecondary)),
          Text(value, style: const TextStyle(fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }
}

class _ExerciseLog {

  const _ExerciseLog({
    required this.exerciseId,
    required this.name,
    required this.weight,
    required this.reps,
    required this.sets,
    this.isCompleted = false,
    this.skipped = false,
    this.notes,
  });
  final String exerciseId;
  final String name;
  final double weight;
  final int reps;
  final int sets;
  final bool isCompleted;
  final bool skipped;

  /// Texto livre do usuário sobre o exercício (`PDR.md` FR-033).
  final String? notes;

  _ExerciseLog copyWith({
    String? exerciseId,
    String? name,
    double? weight,
    int? reps,
    int? sets,
    bool? isCompleted,
    bool? skipped,
    String? notes,
  }) {
    return _ExerciseLog(
      exerciseId: exerciseId ?? this.exerciseId,
      name: name ?? this.name,
      weight: weight ?? this.weight,
      reps: reps ?? this.reps,
      sets: sets ?? this.sets,
      isCompleted: isCompleted ?? this.isCompleted,
      skipped: skipped ?? this.skipped,
      notes: notes ?? this.notes,
    );
  }
}
