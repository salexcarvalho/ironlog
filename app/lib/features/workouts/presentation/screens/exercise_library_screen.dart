import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:material_symbols_icons/symbols.dart';

import '../../../../core/constants/app_constants.dart';
import '../../../../core/utils/exercise_icon_tokens.dart';
import '../../../../shared/di/providers.dart';
import '../../domain/entities/exercise.dart';

/// Exercise Library screen — browse and search all exercises.
class ExerciseLibraryScreen extends ConsumerStatefulWidget {
  const ExerciseLibraryScreen({super.key});

  @override
  ConsumerState<ExerciseLibraryScreen> createState() =>
      _ExerciseLibraryScreenState();
}

class _ExerciseLibraryScreenState extends ConsumerState<ExerciseLibraryScreen> {
  static const List<String> _modalities = [
    'strength',
    'cardio',
    'hiit',
    'mobility',
    'functional',
    'recovery',
  ];
  static const Map<String, List<String>> _trackingTypesByModality = {
    'strength': ['strength'],
    'cardio': ['distance', 'time'],
    'hiit': ['interval', 'time'],
    'mobility': ['time', 'session'],
    'functional': ['time', 'session', 'distance'],
    'recovery': ['time', 'session'],
  };
  static const Map<String, IconData> _materialSymbols = {
    'fitness_center': Symbols.fitness_center,
    'monitor_heart': Symbols.monitor_heart,
    'sprint': Symbols.sprint,
    'self_improvement': Symbols.self_improvement,
    'sports_gymnastics': Symbols.sports_gymnastics,
    'healing': Symbols.healing,
    'directions_run': Symbols.directions_run,
    'directions_bike': Symbols.directions_bike,
    'rowing': Symbols.rowing,
    'sports_martial_arts': Symbols.sports_martial_arts,
    'horizontal_rule': Symbols.horizontal_rule,
    'exercise': Symbols.exercise,
    'hiking': Symbols.hiking,
  };

  String _query = '';
  String? _selectedMuscleGroup;
  String? _selectedModality;
  final _searchController = TextEditingController();

  List<MuscleGroup> _muscleGroups = [];
  List<Exercise> _allExercises = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    setState(() => _isLoading = true);

    try {
      final repository = ref.read(exerciseRepositoryProvider);
      final groups = await repository.getMuscleGroups();
      final exercises = await repository.getAllExercises();

      setState(() {
        _muscleGroups = groups;
        _allExercises = exercises;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
    }
  }

  List<Exercise> get _filteredExercises {
    var list = _allExercises;

    if (_query.isNotEmpty) {
      list = list
          .where((e) => e.name.toLowerCase().contains(_query.toLowerCase()))
          .toList();
    }

    if (_selectedMuscleGroup != null) {
      list =
          list.where((e) => e.muscleGroupId == _selectedMuscleGroup).toList();
    }

    if (_selectedModality != null) {
      list = list.where((e) => e.modality == _selectedModality).toList();
    }

    return list;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Biblioteca de Exercícios'),
        actions: [
          IconButton(
            onPressed: () => _showCustomExerciseDialog(),
            icon: const Icon(Icons.add_circle_outline),
            tooltip: 'Criar personalizado',
          ),
        ],
      ),
      body: Column(
        children: [
          // ── Search Bar ──
          Padding(
            padding: const EdgeInsets.all(IronSpacing.md),
            child: TextField(
              controller: _searchController,
              decoration: InputDecoration(
                hintText: 'Buscar exercício...',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: _query.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () {
                          _searchController.clear();
                          setState(() => _query = '');
                        },
                      )
                    : null,
              ),
              onChanged: (v) => setState(() => _query = v),
            ),
          ),

          // ── Muscle Group Filter Chips ──
          if (!_isLoading)
            SizedBox(
              height: 44,
              child: ListView(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
                children: [
                  FilterChip(
                    label: const Text('Todos'),
                    selected: _selectedMuscleGroup == null,
                    onSelected: (_) =>
                        setState(() => _selectedMuscleGroup = null),
                    backgroundColor: IronColors.surfaceCard,
                    selectedColor: IronColors.orange.withValues(alpha: 0.3),
                    checkmarkColor: IronColors.orange,
                    labelStyle: TextStyle(
                      color: _selectedMuscleGroup == null
                          ? IronColors.orange
                          : IronColors.textSecondary,
                    ),
                  ),
                  const SizedBox(width: IronSpacing.sm),
                  ..._muscleGroups.map((mg) {
                    final selected = _selectedMuscleGroup == mg.id;
                    return Padding(
                      padding: const EdgeInsets.only(right: IronSpacing.sm),
                      child: FilterChip(
                        label: Text(mg.name),
                        selected: selected,
                        onSelected: (_) => setState(
                          () => _selectedMuscleGroup = selected ? null : mg.id,
                        ),
                        backgroundColor: IronColors.surfaceCard,
                        selectedColor: IronColors.orange.withValues(alpha: 0.3),
                        checkmarkColor: IronColors.orange,
                        labelStyle: TextStyle(
                          color: selected
                              ? IronColors.orange
                              : IronColors.textSecondary,
                        ),
                      ),
                    );
                  }),
                ],
              ),
            ),

          // ── Modality Filter Chips ──
          if (!_isLoading)
            SizedBox(
              height: 44,
              child: ListView(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.symmetric(horizontal: IronSpacing.md),
                children: [
                  FilterChip(
                    label: const Text('Todas modalidades'),
                    selected: _selectedModality == null,
                    onSelected: (_) => setState(() => _selectedModality = null),
                    backgroundColor: IronColors.surfaceCard,
                    selectedColor: IronColors.orange.withValues(alpha: 0.3),
                    checkmarkColor: IronColors.orange,
                    labelStyle: TextStyle(
                      color: _selectedModality == null
                          ? IronColors.orange
                          : IronColors.textSecondary,
                    ),
                  ),
                  const SizedBox(width: IronSpacing.sm),
                  ..._modalities.map((modality) {
                    final selected = _selectedModality == modality;
                    return Padding(
                      padding: const EdgeInsets.only(right: IronSpacing.sm),
                      child: FilterChip(
                        label: Text(_modalityLabel(modality)),
                        selected: selected,
                        onSelected: (_) => setState(
                          () => _selectedModality = selected ? null : modality,
                        ),
                        backgroundColor: IronColors.surfaceCard,
                        selectedColor: IronColors.orange.withValues(alpha: 0.3),
                        checkmarkColor: IronColors.orange,
                        labelStyle: TextStyle(
                          color: selected
                              ? IronColors.orange
                              : IronColors.textSecondary,
                        ),
                      ),
                    );
                  }),
                ],
              ),
            ),

          if (!_isLoading) const Divider(),

          // ── Exercise List ──
          Expanded(
            child: _isLoading
                ? const Center(child: CircularProgressIndicator())
                : _filteredExercises.isEmpty
                    ? Center(
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            const Icon(Icons.search_off,
                                size: 48, color: IronColors.textTertiary),
                            const SizedBox(height: IronSpacing.md),
                            Text(
                              'Nenhum exercício encontrado',
                              style: Theme.of(context).textTheme.bodyMedium,
                            ),
                          ],
                        ),
                      )
                    : ListView.builder(
                        itemCount: _filteredExercises.length,
                        itemBuilder: (context, index) {
                          final exercise = _filteredExercises[index];
                          final groupName = _muscleGroups
                              .firstWhere(
                                (mg) => mg.id == exercise.muscleGroupId,
                                orElse: () => const MuscleGroup(
                                    id: '', name: '', colorHex: ''),
                              )
                              .name;
                          final groupColor =
                              _groupColor(exercise.muscleGroupId);
                          final subtitleParts = <String>[];
                          if (groupName.isNotEmpty) {
                            subtitleParts.add(groupName);
                          }
                          subtitleParts.add(_modalityLabel(exercise.modality));
                          subtitleParts
                              .add(_trackingLabel(exercise.trackingType));

                          return ListTile(
                            leading:
                                _buildExerciseLeading(exercise, groupColor),
                            title: Text(exercise.name),
                            subtitle: Text(subtitleParts.join(' • ')),
                            trailing: exercise.isCustom
                                ? PopupMenuButton<String>(
                                    icon: const Icon(Icons.more_horiz,
                                        color: IronColors.textTertiary),
                                    onSelected: (value) =>
                                        _onCustomExerciseAction(
                                            value, exercise),
                                    itemBuilder: (context) => const [
                                      PopupMenuItem(
                                        value: 'edit',
                                        child: Text('Editar'),
                                      ),
                                      PopupMenuItem(
                                        value: 'delete',
                                        child: Text('Excluir'),
                                      ),
                                    ],
                                  )
                                : const Icon(Icons.add,
                                    color: IronColors.textTertiary),
                            onTap: () {
                              Navigator.of(context).pop(exercise);
                            },
                          );
                        },
                      ),
          ),
        ],
      ),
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

  String _modalityLabel(String modality) {
    switch (modality) {
      case 'cardio':
        return 'Cardio';
      case 'hiit':
        return 'HIIT';
      case 'mobility':
        return 'Mobilidade';
      case 'functional':
        return 'Funcional';
      case 'recovery':
        return 'Recuperação';
      default:
        return 'Força';
    }
  }

  String _trackingLabel(String trackingType) {
    switch (trackingType) {
      case 'distance':
        return 'Distância';
      case 'time':
        return 'Tempo';
      case 'interval':
        return 'Intervalos';
      case 'session':
        return 'Sessão';
      default:
        return 'Força';
    }
  }

  Future<void> _onCustomExerciseAction(
    String action,
    Exercise exercise,
  ) async {
    if (action == 'edit') {
      await _showCustomExerciseDialog(existing: exercise);
      return;
    }
    if (action == 'delete') {
      final confirmed = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Excluir exercício?'),
          content: Text('Deseja excluir "${exercise.name}"?'),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(false),
              child: const Text('Cancelar'),
            ),
            TextButton(
              onPressed: () => Navigator.of(context).pop(true),
              child: const Text('Excluir'),
            ),
          ],
        ),
      );
      if (confirmed != true || !mounted) return;

      final repository = ref.read(exerciseRepositoryProvider);
      final result = await repository.deleteCustomExercise(exercise.id);
      result.fold(
        (failure) => ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Erro: ${failure.message}')),
        ),
        (_) async {
          await _loadData();
          if (!mounted) return;
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Exercício excluído')),
          );
        },
      );
    }
  }

  Future<void> _showCustomExerciseDialog({Exercise? existing}) async {
    final repository = ref.read(exerciseRepositoryProvider);
    final messenger = ScaffoldMessenger.of(context);
    final nameController = TextEditingController(text: existing?.name ?? '');
    var selectedMuscleGroup = existing?.muscleGroupId;
    var selectedModality = existing?.modality ?? 'strength';
    var selectedTrackingType = existing?.trackingType ??
        _trackingTypesByModality[selectedModality]!.first;
    var isSaving = false;

    await showDialog<void>(
      context: context,
      builder: (context) {
        return StatefulBuilder(
          builder: (context, setDialogState) {
            final trackingOptions =
                _trackingTypesByModality[selectedModality] ??
                    const ['strength'];
            if (!trackingOptions.contains(selectedTrackingType)) {
              selectedTrackingType = trackingOptions.first;
            }

            return AlertDialog(
              title: Text(
                existing == null
                    ? 'Novo exercício personalizado'
                    : 'Editar exercício',
              ),
              content: SizedBox(
                width: 420,
                child: SingleChildScrollView(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      TextField(
                        controller: nameController,
                        autofocus: true,
                        decoration: const InputDecoration(
                          labelText: 'Nome',
                          hintText: 'Ex: Sprint na esteira',
                        ),
                      ),
                      const SizedBox(height: IronSpacing.md),
                      DropdownButtonFormField<String?>(
                        initialValue: selectedMuscleGroup,
                        decoration: const InputDecoration(
                          labelText: 'Grupo muscular',
                        ),
                        items: [
                          const DropdownMenuItem<String?>(
                            child: Text('Sem grupo'),
                          ),
                          ..._muscleGroups.map(
                            (group) => DropdownMenuItem<String?>(
                              value: group.id,
                              child: Text(group.name),
                            ),
                          ),
                        ],
                        onChanged: (value) {
                          setDialogState(() => selectedMuscleGroup = value);
                        },
                      ),
                      const SizedBox(height: IronSpacing.md),
                      DropdownButtonFormField<String>(
                        initialValue: selectedModality,
                        decoration: const InputDecoration(
                          labelText: 'Modalidade',
                        ),
                        items: _modalities
                            .map(
                              (modality) => DropdownMenuItem<String>(
                                value: modality,
                                child: Text(_modalityLabel(modality)),
                              ),
                            )
                            .toList(),
                        onChanged: (value) {
                          if (value == null) return;
                          setDialogState(() {
                            selectedModality = value;
                            final options =
                                _trackingTypesByModality[selectedModality]!;
                            if (!options.contains(selectedTrackingType)) {
                              selectedTrackingType = options.first;
                            }
                          });
                        },
                      ),
                      const SizedBox(height: IronSpacing.md),
                      DropdownButtonFormField<String>(
                        initialValue: selectedTrackingType,
                        decoration: const InputDecoration(
                          labelText: 'Tipo de tracking',
                        ),
                        items: trackingOptions
                            .map(
                              (type) => DropdownMenuItem<String>(
                                value: type,
                                child: Text(_trackingLabel(type)),
                              ),
                            )
                            .toList(),
                        onChanged: (value) {
                          if (value == null) return;
                          setDialogState(() => selectedTrackingType = value);
                        },
                      ),
                    ],
                  ),
                ),
              ),
              actions: [
                TextButton(
                  onPressed:
                      isSaving ? null : () => Navigator.of(context).pop(),
                  child: const Text('Cancelar'),
                ),
                ElevatedButton(
                  onPressed: isSaving
                      ? null
                      : () async {
                          final name = nameController.text.trim();
                          if (name.isEmpty) return;
                          setDialogState(() => isSaving = true);

                          final defaultImageAsset =
                              _defaultAssetForModality(selectedModality);
                          final result = existing == null
                              ? await repository.createCustomExercise(
                                  name: name,
                                  muscleGroupId: selectedMuscleGroup,
                                  modality: selectedModality,
                                  trackingType: selectedTrackingType,
                                  imageAsset: defaultImageAsset,
                                )
                              : await repository.updateCustomExercise(
                                  id: existing.id,
                                  name: name,
                                  muscleGroupId: selectedMuscleGroup,
                                  modality: selectedModality,
                                  trackingType: selectedTrackingType,
                                  imageAsset: defaultImageAsset,
                                );

                          if (!mounted) return;
                          result.fold(
                            (failure) {
                              setDialogState(() => isSaving = false);
                              messenger.showSnackBar(
                                SnackBar(
                                    content: Text('Erro: ${failure.message}')),
                              );
                            },
                            (_) async {
                              Navigator.of(context).pop();
                              await _loadData();
                              if (!mounted) return;
                              messenger.showSnackBar(
                                SnackBar(
                                  content: Text(
                                    existing == null
                                        ? 'Exercício criado'
                                        : 'Exercício atualizado',
                                  ),
                                ),
                              );
                            },
                          );
                        },
                  child: isSaving
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : Text(existing == null ? 'Criar' : 'Salvar'),
                ),
              ],
            );
          },
        );
      },
    );

    nameController.dispose();
  }

  String _defaultAssetForModality(String modality) {
    return exerciseIconTokenForModality(modality);
  }

  Widget _buildExerciseLeading(Exercise exercise, Color groupColor) {
    final imageAsset = exercise.imageAsset?.trim();
    final isDefaultExercise =
        exercise.id.startsWith('ex_') && !exercise.id.startsWith('ex_custom_');

    final symbolName = isDefaultExercise
        ? exerciseSymbolForExercise(
            exerciseId: exercise.id,
            modality: exercise.modality,
          )
        : (materialSymbolNameFromToken(imageAsset) ??
            exerciseSymbolForModality(exercise.modality));

    final symbolIcon = _materialSymbols[symbolName];
    if (symbolIcon != null) {
      return ClipRRect(
        borderRadius: BorderRadius.circular(10),
        child: Container(
          width: 44,
          height: 44,
          color: groupColor.withValues(alpha: 0.12),
          padding: const EdgeInsets.all(6),
          child: Icon(symbolIcon, color: groupColor, size: 22),
        ),
      );
    }

    if (imageAsset != null && imageAsset.isNotEmpty) {
      return ClipRRect(
        borderRadius: BorderRadius.circular(10),
        child: Container(
          width: 44,
          height: 44,
          color: groupColor.withValues(alpha: 0.12),
          padding: const EdgeInsets.all(6),
          child: imageAsset.endsWith('.svg')
              ? SvgPicture.asset(
                  imageAsset,
                )
              : Image.asset(
                  imageAsset,
                  fit: BoxFit.contain,
                ),
        ),
      );
    }

    return CircleAvatar(
      backgroundColor: groupColor.withValues(alpha: 0.2),
      child: Icon(Icons.fitness_center, color: groupColor, size: 20),
    );
  }
}
