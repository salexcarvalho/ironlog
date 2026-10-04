import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:uuid/uuid.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../../premium/domain/repositories/premium_repository.dart';
import '../../../premium/presentation/acesso_premium.dart';
import '../../../premium/presentation/screens/premium_screen.dart';
import '../../domain/entities/exercise.dart';
import '../../domain/entities/workout_template.dart';
import 'active_workout_screen.dart';
import 'exercise_library_screen.dart';

/// Workout Templates screen — list, create, edit, delete templates.
class WorkoutTemplatesScreen extends ConsumerStatefulWidget {
  const WorkoutTemplatesScreen({super.key});

  @override
  ConsumerState<WorkoutTemplatesScreen> createState() =>
      _WorkoutTemplatesScreenState();
}

class _WorkoutTemplatesScreenState
    extends ConsumerState<WorkoutTemplatesScreen> {
  List<WorkoutTemplate> _templates = [];
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadTemplates();
  }

  Future<void> _loadTemplates() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final repository = ref.read(workoutTemplateRepositoryProvider);
      final templates = await repository.getTemplates();
      setState(() {
        _templates = templates;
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
        title: const Text('Meus Treinos'),
        actions: [
          IconButton(
            icon: const Icon(Icons.public_outlined),
            onPressed: () => context.push('/community'),
            tooltip: 'Biblioteca da comunidade',
          ),
          IconButton(
            icon: const Icon(Icons.auto_awesome),
            onPressed: _openAiWorkoutPlan,
            tooltip: 'Criar treino com IA',
          ),
          IconButton(
            icon: const Icon(Icons.add),
            onPressed: _showCreationSheet,
            tooltip: 'Criar treino',
          ),
        ],
      ),
      body: _isLoading
          ? const AsyncLoadingView(
              topSpacing: 140,
              message: 'Carregando treinos...',
            )
          : _error != null
              ? Padding(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: AsyncErrorView(
                    message: _error!,
                    onRetry: _loadTemplates,
                  ),
                )
              : _templates.isEmpty
                  ? Padding(
                      padding: const EdgeInsets.all(IronSpacing.md),
                      child: AsyncEmptyView(
                        icon: Icons.fitness_center_outlined,
                        title: 'Nenhum treino criado ainda',
                        subtitle: 'Crie seu primeiro treino para começar.',
                        actionLabel: 'Criar treino',
                        onAction: _showCreateTemplateDialog,
                      ),
                    )
                  : _buildTemplateList(context),
    );
  }

  Widget _buildTemplateList(BuildContext context) {
    return ListView.builder(
      padding: const EdgeInsets.all(IronSpacing.md),
      itemCount: _templates.length + 1, // +1 for AI hint card slot
      itemBuilder: (context, index) {
        if (index == 0) return _buildAiHintCard(context);
        final template = _templates[index - 1];
        return Card(
          margin: const EdgeInsets.only(bottom: IronSpacing.md),
          child: ListTile(
            leading: CircleAvatar(
              backgroundColor: IronColors.orange.withValues(alpha: 0.2),
              child: const Icon(Icons.fitness_center, color: IronColors.orange),
            ),
            title: Text(template.name),
            subtitle: Text('${template.exerciseCount} exercícios'),
            trailing: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                IconButton(
                  icon: const Icon(Icons.play_arrow),
                  color: IronColors.success,
                  onPressed: () => _startWorkout(template),
                ),
                PopupMenuButton<String>(
                  onSelected: (v) => _handleMenuAction(v, template),
                  itemBuilder: (context) => [
                    const PopupMenuItem(value: 'edit', child: Text('Editar')),
                    const PopupMenuItem(
                      value: 'delete',
                      child: Text('Excluir',
                          style: TextStyle(color: IronColors.error)),
                    ),
                  ],
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildAiHintCard(BuildContext context) {
    final hintAsync = ref.watch(aiWorkoutHintProvider);
    return hintAsync.maybeWhen(
      data: (hint) {
        if (hint == null) return const SizedBox.shrink();
        return Container(
          margin: const EdgeInsets.only(bottom: IronSpacing.md),
          padding: const EdgeInsets.all(IronSpacing.md),
          decoration: BoxDecoration(
            gradient: LinearGradient(
              colors: [
                IronColors.orange.withValues(alpha: 0.15),
                IronColors.surfaceCard,
              ],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: IronColors.orange.withValues(alpha: 0.4),
            ),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.auto_awesome,
                  color: IronColors.orange, size: 20),
              const SizedBox(width: IronSpacing.sm),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      hint.title,
                      style: Theme.of(context).textTheme.titleSmall?.copyWith(
                            color: IronColors.orange,
                          ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      hint.description,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
              TextButton(
                onPressed: _showCreationSheet,
                style: TextButton.styleFrom(
                  padding: EdgeInsets.zero,
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
                child: const Text('Treinar'),
              ),
            ],
          ),
        );
      },
      orElse: () => const SizedBox.shrink(),
    );
  }

  void _showCreationSheet() {
    showModalBottomSheet<void>(
      context: context,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: IronSpacing.md),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(IronSpacing.lg,
                    IronSpacing.sm, IronSpacing.lg, IronSpacing.md),
                child: Text(
                  'Como quer começar?',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
              ListTile(
                leading: const CircleAvatar(
                  backgroundColor: IronColors.orange,
                  child:
                      Icon(Icons.fitness_center, color: Colors.white, size: 20),
                ),
                title: const Text('Do zero'),
                subtitle: const Text('Monte seu próprio treino'),
                onTap: () {
                  Navigator.of(context).pop();
                  _showCreateTemplateDialog();
                },
              ),
              ListTile(
                leading: const CircleAvatar(
                  backgroundColor: IronColors.info,
                  child:
                      Icon(Icons.people_outline, color: Colors.white, size: 20),
                ),
                title: const Text('Importar da comunidade'),
                subtitle: const Text('Use um treino compartilhado'),
                onTap: () {
                  Navigator.of(context).pop();
                  context.push('/community');
                },
              ),
              ListTile(
                leading: const CircleAvatar(
                  backgroundColor: IronColors.success,
                  child:
                      Icon(Icons.auto_awesome, color: Colors.white, size: 20),
                ),
                title: const Text('Gerar com IA'),
                subtitle: const Text('Deixa a IA montar um treino pra você'),
                onTap: () {
                  Navigator.of(context).pop();
                  _openAiWorkoutPlan();
                },
              ),
              const SizedBox(height: IronSpacing.sm),
            ],
          ),
        ),
      ),
    );
  }

  void _showCreateTemplateDialog() {
    // `FR-024` — o plano gratuito vai até 4 modelos. O limite estava só no
    // PDR: `templates_unlimited` existia na lista de recursos e nenhuma tela o
    // consultava, então o gratuito criava quantos quisesse.
    final semLimite = temAcessoPremium(ref, PremiumFeatureCodes.templatesUnlimited);
    if (!semLimite && _templates.length >= LimitesDoPlanoGratuito.modelosDeTreino) {
      ofertarPremium(
        context,
        'O plano gratuito guarda até ${LimitesDoPlanoGratuito.modelosDeTreino} treinos. '
        'Assine para criar quantos quiser.',
      );
      return;
    }

    showDialog(
      context: context,
      builder: (context) => const _CreateTemplateDialog(),
    ).then((_) => _loadTemplates());
  }

  /// `PDR.md` FR-021: "user can edit a template — modify exercises and defaults".
  ///
  /// O item "Editar" do menu existia com um `// TODO` no corpo do `case`, e
  /// `updateTemplate` estava escrito no repositório sem nenhum chamador. O
  /// limite do plano gratuito não entra aqui: editar não cria modelo novo.
  void _abrirEdicao(WorkoutTemplate template) {
    showDialog(
      context: context,
      builder: (context) => _CreateTemplateDialog(template: template),
    ).then((_) => _loadTemplates());
  }

  void _openAiWorkoutPlan() {
    final premiumRepo = ref.read(premiumRepositoryProvider);
    final sessionIsPremium =
        ref.read(authSessionProvider)?.user.isPremium ?? false;
    final hasAccess = sessionIsPremium ||
        premiumRepo.isFeatureAvailable(PremiumFeatureCodes.aiWorkoutPlan);

    if (!hasAccess) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Treino com IA é um recurso Premium'),
        ),
      );
      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (context) => const PremiumScreen(),
        ),
      );
      return;
    }

    context.push('/ai-workout-plan');
  }

  void _startWorkout(WorkoutTemplate template) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (context) => ActiveWorkoutScreen(template: template),
      ),
    );
  }

  void _handleMenuAction(String action, WorkoutTemplate template) {
    switch (action) {
      case 'edit':
        _abrirEdicao(template);
        break;
      case 'delete':
        _confirmDelete(template);
        break;
    }
  }

  Future<void> _confirmDelete(WorkoutTemplate template) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Excluir treino?'),
        content: Text('Tem certeza que deseja excluir "${template.name}"?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancelar'),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            style: TextButton.styleFrom(foregroundColor: IronColors.error),
            child: const Text('Excluir'),
          ),
        ],
      ),
    );

    if (confirmed == true && mounted) {
      final repository = ref.read(workoutTemplateRepositoryProvider);
      final result = await repository.deleteTemplate(template.id);
      result.fold(
        (failure) => ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Erro: ${failure.message}')),
        ),
        (_) => _loadTemplates(),
      );
    }
  }
}

/// Dialog to create a new workout template.
class _CreateTemplateDialog extends ConsumerStatefulWidget {
  const _CreateTemplateDialog({this.template});

  /// Modelo a editar. Nulo cria um novo.
  final WorkoutTemplate? template;

  @override
  ConsumerState<_CreateTemplateDialog> createState() =>
      _CreateTemplateDialogState();
}

class _CreateTemplateDialogState extends ConsumerState<_CreateTemplateDialog> {
  final _nameController = TextEditingController();
  final List<Exercise> _selectedExercises = [];
  bool _isSaving = false;
  bool _carregando = false;

  bool get _editando => widget.template != null;

  @override
  void initState() {
    super.initState();
    final template = widget.template;
    if (template == null) return;
    _nameController.text = template.name;
    _carregarExerciciosDoModelo(template);
  }

  /// O modelo guarda só o `exerciseId`; a lista da tela precisa do nome.
  Future<void> _carregarExerciciosDoModelo(WorkoutTemplate template) async {
    setState(() => _carregando = true);
    final repositorio = ref.read(exerciseRepositoryProvider);
    final encontrados = <Exercise>[];
    for (final item in template.exercises) {
      final exercicio = await repositorio.getExerciseById(item.exerciseId);
      if (exercicio != null) encontrados.add(exercicio);
    }
    if (!mounted) return;
    setState(() {
      _selectedExercises
        ..clear()
        ..addAll(encontrados);
      _carregando = false;
    });
  }

  @override
  void dispose() {
    _nameController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(_editando ? 'Editar Treino' : 'Novo Treino'),
      content: SizedBox(
        width: 400,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: _nameController,
              decoration: const InputDecoration(
                labelText: 'Nome do treino',
                hintText: 'Ex: Peito & Tríceps',
              ),
              autofocus: true,
            ),
            const SizedBox(height: IronSpacing.md),
            Row(
              children: [
                Text('Exercícios: ${_selectedExercises.length}',
                    style: Theme.of(context).textTheme.bodyMedium),
                const Spacer(),
                TextButton.icon(
                  onPressed: _addExercise,
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Adicionar'),
                ),
              ],
            ),
            const SizedBox(height: IronSpacing.sm),
            // `PDR.md` FR-023 pede arrastar e soltar para reordenar. A lista
            // era um `ListView` comum com um ícone de alça que não arrastava
            // nada: a promessa estava desenhada na tela e não existia. A ordem
            // aqui é a `orderIndex` gravada no modelo, que é a ordem em que o
            // treino aparece na hora de treinar.
            ConstrainedBox(
              constraints: const BoxConstraints(maxHeight: 200),
              child: _carregando
                  ? const Center(child: CircularProgressIndicator())
                  : ReorderableListView.builder(
                      shrinkWrap: true,
                      buildDefaultDragHandles: false,
                      itemCount: _selectedExercises.length,
                      // `onReorderItem` e não `onReorder`: o segundo está
                      // depreciado desde a 3.41 e exigia corrigir o índice de
                      // destino à mão quando o item desce na lista.
                      onReorderItem: (de, para) {
                        setState(() {
                          final movido = _selectedExercises.removeAt(de);
                          _selectedExercises.insert(para, movido);
                        });
                      },
                      itemBuilder: (context, index) {
                        final ex = _selectedExercises[index];
                        return ListTile(
                          key: ValueKey('${ex.id}_$index'),
                          dense: true,
                          contentPadding: EdgeInsets.zero,
                          leading: ReorderableDragStartListener(
                            index: index,
                            child: const Icon(Icons.drag_indicator,
                                color: IronColors.textTertiary, size: 18),
                          ),
                          title: Text(ex.name,
                              style: Theme.of(context).textTheme.bodyMedium),
                          trailing: IconButton(
                            icon: const Icon(Icons.close, size: 18),
                            color: IronColors.textTertiary,
                            onPressed: () => setState(
                                () => _selectedExercises.removeAt(index)),
                          ),
                        );
                      },
                    ),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: _isSaving ? null : () => Navigator.of(context).pop(),
          child: const Text('Cancelar'),
        ),
        ElevatedButton(
          onPressed: _selectedExercises.isNotEmpty &&
                  _nameController.text.isNotEmpty &&
                  !_isSaving
              ? _saveTemplate
              : null,
          child: _isSaving
              ? const SizedBox(
                  width: 16,
                  height: 16,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Text('Salvar'),
        ),
      ],
    );
  }

  Future<void> _addExercise() async {
    final result = await showDialog<Exercise>(
      context: context,
      builder: (context) => const Dialog(
        child: SizedBox(
          width: 400,
          height: 500,
          child: ExerciseLibraryScreen(),
        ),
      ),
    );
    if (result != null && mounted) {
      setState(() {
        _selectedExercises.add(result);
      });
    }
  }

  Future<void> _saveTemplate() async {
    setState(() => _isSaving = true);

    final repository = ref.read(workoutTemplateRepositoryProvider);
    final exercises = _selectedExercises
        .asMap()
        .entries
        .map((e) => TemplateExercise(
              id: const Uuid().v4(),
              templateId: '', // will be set by repository
              exerciseId: e.value.id,
              orderIndex: e.key,
            ))
        .toList();

    final anterior = widget.template;
    final result = anterior == null
        ? await repository.createTemplate(
            name: _nameController.text.trim(),
            exercises: exercises,
          )
        : await repository.updateTemplate(
            anterior.copyWith(
              name: _nameController.text.trim(),
              exercises: exercises
                  .map((e) => e.copyWith(templateId: anterior.id))
                  .toList(),
              updatedAt: DateTime.now(),
            ),
          );

    result.fold(
      (failure) {
        setState(() => _isSaving = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Erro: ${failure.message}')),
        );
      },
      (_) {
        if (mounted) {
          Navigator.of(context).pop();
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(_editando
                  ? 'Treino atualizado com sucesso!'
                  : 'Treino criado com sucesso!'),
            ),
          );
        }
      },
    );
  }
}
