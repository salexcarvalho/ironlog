import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../../premium/domain/repositories/premium_repository.dart';
import '../../../premium/presentation/screens/premium_screen.dart';
import '../../../workouts/domain/entities/workout_template.dart';
import '../../../workouts/presentation/screens/active_workout_screen.dart';

class AiWorkoutPlanScreen extends ConsumerStatefulWidget {
  const AiWorkoutPlanScreen({super.key});

  @override
  ConsumerState<AiWorkoutPlanScreen> createState() => _AiWorkoutPlanScreenState();
}

class _AiWorkoutPlanScreenState extends ConsumerState<AiWorkoutPlanScreen> {
  final _objectiveController = TextEditingController();
  final _equipmentController = TextEditingController();
  final _limitationsController = TextEditingController();
  final _notesController = TextEditingController();

  bool _loadingConfig = true;
  bool _isGenerating = false;
  bool _isSaving = false;
  bool _hasAccess = true;
  String? _error;
  Map<String, dynamic>? _providerConfig;
  Map<String, dynamic>? _plan;

  String _level = 'intermediate';
  int _daysPerWeek = 4;
  int _durationMinutes = 60;

  @override
  void initState() {
    super.initState();
    _objectiveController.text = 'Ganho de massa muscular com condicionamento';
    _loadProviderConfig();
  }

  @override
  void dispose() {
    _objectiveController.dispose();
    _equipmentController.dispose();
    _limitationsController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Criar treino com IA')),
      body: _loadingConfig
          ? const AsyncLoadingView(
              topSpacing: 120,
              message: 'Carregando configuração de IA...',
            )
          : !_hasAccess
              ? _buildPremiumLockedState(context)
          : _error != null
              ? Padding(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: AsyncErrorView(
                    message: _error!,
                    onRetry: _loadProviderConfig,
                  ),
                )
              : ListView(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  children: [
                    _buildProviderCard(),
                    const SizedBox(height: IronSpacing.md),
                    _buildWizardCard(),
                    const SizedBox(height: IronSpacing.md),
                    if (_isGenerating)
                      const AsyncLoadingView(
                        topSpacing: 40,
                        message: 'Gerando plano com IA...',
                      ),
                    if (!_isGenerating && _plan != null) _buildPlanPreview(),
                  ],
                ),
    );
  }

  Widget _buildProviderCard() {
    final provider = (_providerConfig?['provider'] ?? 'desconhecido').toString();
    final model = (_providerConfig?['model'] ?? 'desconhecido').toString();
    final fallbackProvider = (_providerConfig?['fallback_provider'] ?? '').toString();

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Provedor de IA', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: IronSpacing.sm),
            Text('Primário: $provider · modelo: $model'),
            if (fallbackProvider.isNotEmpty)
              Text('Fallback: $fallbackProvider'),
            const SizedBox(height: IronSpacing.xs),
            const Text(
              'A IA do celular pode ser usada manualmente (copy/paste). O fluxo oficial do app usa o backend seguro.',
              style: TextStyle(color: IronColors.textSecondary),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildWizardCard() {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextField(
              controller: _objectiveController,
              decoration: const InputDecoration(
                labelText: 'Objetivo',
                hintText: 'Ex.: Hipertrofia + cardio',
              ),
            ),
            const SizedBox(height: IronSpacing.sm),
            DropdownButtonFormField<String>(
              initialValue: _level,
              decoration: const InputDecoration(labelText: 'Nível'),
              items: const [
                DropdownMenuItem(value: 'beginner', child: Text('Iniciante')),
                DropdownMenuItem(value: 'intermediate', child: Text('Intermediário')),
                DropdownMenuItem(value: 'advanced', child: Text('Avançado')),
              ],
              onChanged: (value) {
                if (value == null) return;
                setState(() => _level = value);
              },
            ),
            const SizedBox(height: IronSpacing.sm),
            Row(
              children: [
                Expanded(
                  child: DropdownButtonFormField<int>(
                    initialValue: _daysPerWeek,
                    decoration: const InputDecoration(labelText: 'Dias/semana'),
                    items: List.generate(
                      7,
                      (index) => DropdownMenuItem(
                        value: index + 1,
                        child: Text('${index + 1}x'),
                      ),
                    ),
                    onChanged: (value) {
                      if (value == null) return;
                      setState(() => _daysPerWeek = value);
                    },
                  ),
                ),
                const SizedBox(width: IronSpacing.sm),
                Expanded(
                  child: DropdownButtonFormField<int>(
                    initialValue: _durationMinutes,
                    decoration: const InputDecoration(labelText: 'Min/sessão'),
                    items: const [30, 40, 50, 60, 75, 90]
                        .map((m) => DropdownMenuItem(value: m, child: Text('$m min')))
                        .toList(),
                    onChanged: (value) {
                      if (value == null) return;
                      setState(() => _durationMinutes = value);
                    },
                  ),
                ),
              ],
            ),
            const SizedBox(height: IronSpacing.sm),
            TextField(
              controller: _equipmentController,
              decoration: const InputDecoration(
                labelText: 'Equipamentos (separados por vírgula)',
                hintText: 'halteres, barra, esteira',
              ),
            ),
            const SizedBox(height: IronSpacing.sm),
            TextField(
              controller: _limitationsController,
              decoration: const InputDecoration(
                labelText: 'Limitações (separadas por vírgula)',
                hintText: 'dor lombar, joelho sensível',
              ),
            ),
            const SizedBox(height: IronSpacing.sm),
            TextField(
              controller: _notesController,
              minLines: 2,
              maxLines: 3,
              decoration: const InputDecoration(
                labelText: 'Notas adicionais',
              ),
            ),
            const SizedBox(height: IronSpacing.md),
            FilledButton.icon(
              onPressed: _isGenerating ? null : _generatePlan,
              icon: const Icon(Icons.auto_awesome),
              label: Text(_isGenerating ? 'Gerando...' : 'Gerar plano com IA'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildPlanPreview() {
    final plan = _plan ?? const <String, dynamic>{};
    final title = (plan['title'] ?? 'Plano IA').toString();
    final rationale = (plan['rationale'] ?? '').toString();
    final sessions = (plan['sessions'] is List)
        ? (plan['sessions'] as List)
            .whereType<Map>()
            .map((e) => e.cast<String, dynamic>())
            .toList()
        : const <Map<String, dynamic>>[];

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: IronSpacing.xs),
            Text(rationale, style: const TextStyle(color: IronColors.textSecondary)),
            const SizedBox(height: IronSpacing.md),
            ...sessions.map((session) {
              final day = (session['day'] ?? 'Dia').toString();
              final focus = (session['focus'] ?? '').toString();
              final exercises = (session['exercises'] is List)
                  ? (session['exercises'] as List)
                      .whereType<Map>()
                      .map((e) => e.cast<String, dynamic>())
                      .toList()
                  : const <Map<String, dynamic>>[];
              return Container(
                margin: const EdgeInsets.only(bottom: IronSpacing.sm),
                padding: const EdgeInsets.all(IronSpacing.sm),
                decoration: BoxDecoration(
                  color: IronColors.surfaceCard,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: IronColors.border),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('$day · $focus', style: Theme.of(context).textTheme.titleSmall),
                    const SizedBox(height: 6),
                    ...exercises.take(8).map(
                      (exercise) => Text(
                        '• ${(exercise['name'] ?? 'Exercício').toString()} '
                        '${_formatExerciseMeta(exercise)}',
                        style: const TextStyle(fontSize: 13),
                      ),
                    ),
                    if (exercises.length > 8)
                      Text(
                        '+${exercises.length - 8} exercícios',
                        style: const TextStyle(color: IronColors.textSecondary),
                      ),
                  ],
                ),
              );
            }),
            const SizedBox(height: IronSpacing.sm),
            FilledButton.icon(
              onPressed: _isSaving ? null : _savePlanAsTemplate,
              icon: _isSaving
                  ? const SizedBox(
                      width: 14,
                      height: 14,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.save_outlined),
              label: Text(_isSaving ? 'Salvando...' : 'Salvar como treino'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _loadProviderConfig() async {
    setState(() {
      _loadingConfig = true;
      _error = null;
    });

    final premiumRepo = ref.read(premiumRepositoryProvider);
    final sessionIsPremium = ref.read(authSessionProvider)?.user.isPremium ?? false;
    final hasAccess = sessionIsPremium ||
        premiumRepo.isFeatureAvailable(PremiumFeatureCodes.aiWorkoutPlan);
    if (!hasAccess) {
      setState(() {
        _hasAccess = false;
        _loadingConfig = false;
      });
      return;
    }

    final session = ref.read(authSessionProvider);
    final token = session?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();

    if (token.isEmpty || baseUrl.isEmpty) {
      setState(() {
        _hasAccess = true;
        _loadingConfig = false;
        _error = 'Faça login para usar o gerador de treino com IA.';
      });
      return;
    }

    try {
      final uri = _buildUri(baseUrl, '/ai/providers/config');
      final response = await http.get(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
      if (response.statusCode != 200) {
        setState(() {
          _loadingConfig = false;
          _error = 'Falha ao carregar configuração de IA (HTTP ${response.statusCode}).';
        });
        return;
      }

      final decoded = jsonDecode(response.body);
      setState(() {
        _hasAccess = true;
        _providerConfig = _extractMap(decoded);
        _loadingConfig = false;
      });
    } catch (e) {
      setState(() {
        _hasAccess = true;
        _loadingConfig = false;
        _error = 'Erro ao conectar com IA: $e';
      });
    }
  }

  Future<void> _generatePlan() async {
    final objective = _objectiveController.text.trim();
    if (objective.length < 3) {
      _showSnack('Informe um objetivo com pelo menos 3 caracteres.');
      return;
    }

    final session = ref.read(authSessionProvider);
    final token = session?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      _showSnack('Faça login para gerar treino com IA.');
      return;
    }

    setState(() {
      _isGenerating = true;
      _plan = null;
    });

    try {
      final uri = _buildUri(baseUrl, '/ai/workout-plan/generate');
      final response = await http.post(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
        body: jsonEncode({
          'objective': objective,
          'level': _level,
          'days_per_week': _daysPerWeek,
          'duration_minutes': _durationMinutes,
          'equipment': _splitCsv(_equipmentController.text),
          'limitations': _splitCsv(_limitationsController.text),
          'notes': _notesController.text.trim().isEmpty
              ? null
              : _notesController.text.trim(),
        }),
      );

      if (response.statusCode != 200) {
        _showSnack('Falha ao gerar plano (HTTP ${response.statusCode}).');
        return;
      }

      final decoded = jsonDecode(response.body);
      final data = _extractMap(decoded);
      setState(() {
        _plan = data;
      });
    } catch (e) {
      _showSnack('Erro ao gerar plano: $e');
    } finally {
      if (mounted) {
        setState(() => _isGenerating = false);
      }
    }
  }

  Future<void> _savePlanAsTemplate() async {
    final plan = _plan;
    if (plan == null) return;

    setState(() => _isSaving = true);
    try {
      final sessions = (plan['sessions'] is List)
          ? (plan['sessions'] as List)
              .whereType<Map>()
              .map((e) => e.cast<String, dynamic>())
              .toList()
          : const <Map<String, dynamic>>[];

      final exerciseRepo = ref.read(exerciseRepositoryProvider);
      final templateRepo = ref.read(workoutTemplateRepositoryProvider);

      final existingExercises = await exerciseRepo.getAllExercises();
      final idByName = {
        for (final exercise in existingExercises)
          _normalize(exercise.name): exercise.id,
      };

      final entries = <TemplateExercise>[];
      final usedIds = <String>{};
      var orderIndex = 0;

      for (final session in sessions) {
        final exercises = (session['exercises'] is List)
            ? (session['exercises'] as List)
                .whereType<Map>()
                .map((e) => e.cast<String, dynamic>())
                .toList()
            : const <Map<String, dynamic>>[];

        for (final rawExercise in exercises) {
          final exerciseName = (rawExercise['name'] ?? '').toString().trim();
          if (exerciseName.isEmpty) continue;

          final normalizedName = _normalize(exerciseName);
          var exerciseId = idByName[normalizedName];

          if (exerciseId == null) {
            final created = await exerciseRepo.createCustomExercise(
              name: exerciseName,
              modality: _guessModality(_objectiveController.text),
              trackingType: _guessTrackingType(_objectiveController.text),
            );
            created.fold(
              (_) => exerciseId = null,
              (exercise) {
                exerciseId = exercise.id;
                idByName[normalizedName] = exercise.id;
              },
            );
          }

          if (exerciseId == null || usedIds.contains(exerciseId)) continue;
          final resolvedExerciseId = exerciseId;
          if (resolvedExerciseId == null) continue;
          usedIds.add(resolvedExerciseId);

          entries.add(
            TemplateExercise(
              id: 'ai_${DateTime.now().microsecondsSinceEpoch}_$orderIndex',
              templateId: '',
              exerciseId: resolvedExerciseId,
              orderIndex: orderIndex,
              defaultSets: _toInt(rawExercise['sets']) ?? 3,
              defaultReps: _toInt(rawExercise['reps']) ?? 10,
              defaultWeightKg: _toDouble(rawExercise['default_weight']),
            ),
          );
          orderIndex += 1;
        }
      }

      if (entries.isEmpty) {
        _showSnack('A IA não retornou exercícios válidos para salvar.');
        return;
      }

      final title = (plan['title'] ?? 'Treino com IA').toString();
      final rationale = (plan['rationale'] ?? '').toString();

      final createdTemplateResult = await templateRepo.createTemplate(
        name: title,
        description: rationale,
        exercises: entries,
      );

      await createdTemplateResult.fold(
        (failure) async {
          _showSnack('Falha ao salvar treino: ${failure.message}');
        },
        (template) async {
          _showSnack('Treino salvo com sucesso.');
          if (!mounted) return;
          final startNow = await showDialog<bool>(
            context: context,
            builder: (context) => AlertDialog(
              title: const Text('Treino salvo'),
              content: const Text('Deseja iniciar este treino agora?'),
              actions: [
                TextButton(
                  onPressed: () => Navigator.of(context).pop(false),
                  child: const Text('Depois'),
                ),
                ElevatedButton(
                  onPressed: () => Navigator.of(context).pop(true),
                  child: const Text('Iniciar'),
                ),
              ],
            ),
          );

          if (startNow == true && mounted) {
            await Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => ActiveWorkoutScreen(template: template),
              ),
            );
          }
        },
      );
    } finally {
      if (mounted) {
        setState(() => _isSaving = false);
      }
    }
  }

  String _formatExerciseMeta(Map<String, dynamic> exercise) {
    final sets = _toInt(exercise['sets']);
    final repsRaw = exercise['reps'];
    final reps = repsRaw is String ? repsRaw : _toInt(repsRaw)?.toString();
    if (sets == null && reps == null) return '';
    if (sets != null && reps != null) return '($sets x $reps)';
    if (sets != null) return '($sets séries)';
    return '($reps reps)';
  }

  List<String> _splitCsv(String text) {
    return text
        .split(',')
        .map((item) => item.trim())
        .where((item) => item.isNotEmpty)
        .toList();
  }

  Map<String, dynamic> _extractMap(dynamic decoded) {
    if (decoded is Map<String, dynamic>) {
      final wrapped = decoded['data'];
      if (wrapped is Map<String, dynamic>) {
        return wrapped;
      }
      return decoded;
    }
    if (decoded is Map) {
      return decoded.cast<String, dynamic>();
    }
    return <String, dynamic>{};
  }

  Uri _buildUri(String baseUrl, String path) {
    var normalized = baseUrl;
    if (normalized.endsWith('/')) {
      normalized = normalized.substring(0, normalized.length - 1);
    }
    if (normalized.endsWith('/api/v1')) {
      return Uri.parse('$normalized$path');
    }
    return Uri.parse('$normalized/api/v1$path');
  }

  int? _toInt(dynamic value) {
    if (value == null) return null;
    if (value is int) return value;
    if (value is num) return value.toInt();
    if (value is String) {
      final direct = int.tryParse(value.trim());
      if (direct != null) return direct;
      final match = RegExp(r'(\d+)').firstMatch(value);
      if (match != null) return int.tryParse(match.group(1)!);
    }
    return null;
  }

  double? _toDouble(dynamic value) {
    if (value == null) return null;
    if (value is double) return value;
    if (value is int) return value.toDouble();
    if (value is num) return value.toDouble();
    if (value is String) return double.tryParse(value.replaceAll(',', '.'));
    return null;
  }

  String _normalize(String text) => text.trim().toLowerCase();

  String _guessModality(String objective) {
    final value = objective.toLowerCase();
    if (value.contains('hiit')) return 'hiit';
    if (value.contains('cardio') || value.contains('corrida') || value.contains('bike')) {
      return 'cardio';
    }
    if (value.contains('mobilidade') || value.contains('along')) {
      return 'mobility';
    }
    return 'strength';
  }

  String _guessTrackingType(String objective) {
    final modality = _guessModality(objective);
    if (modality == 'cardio') return 'distance';
    if (modality == 'hiit') return 'interval';
    if (modality == 'mobility') return 'time';
    return 'strength';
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
              'Treino com IA é exclusivo do Premium',
              style: Theme.of(context).textTheme.titleMedium,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: IronSpacing.sm),
            Text(
              'Desbloqueie planos personalizados com IA em poucos passos.',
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

  void _showSnack(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }
}
