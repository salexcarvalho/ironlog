import 'dart:convert';

import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/i18n/app_i18n.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../../workouts/domain/entities/workout_template.dart';
import '../../../workouts/presentation/screens/active_workout_screen.dart';

class CommunityScreen extends ConsumerStatefulWidget {
  const CommunityScreen({super.key});

  @override
  ConsumerState<CommunityScreen> createState() => _CommunityScreenState();
}

class _CommunityScreenState extends ConsumerState<CommunityScreen> {
  bool _isLoading = true;
  String? _error;
  List<Map<String, dynamic>> _feed = const [];
  List<Map<String, dynamic>> _templates = const [];
  String? _usingTemplateId;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  Widget build(BuildContext context) {
    final i18n = AppI18n.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(i18n.t('community_title')),
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: _buildBody(),
      ),
    );
  }

  Widget _buildBody() {
    final i18n = AppI18n.of(context);
    final tenant = ref.watch(tenantConfigProvider);
    final showGlobalRanking = tenant.features.showGlobalRanking;
    final showGlobalChallenges = tenant.features.showGlobalChallenges;
    if (_isLoading) {
      return ListView(
        children: const [
          AsyncLoadingView(
            topSpacing: 180,
            message: 'Carregando comunidade...',
          ),
        ],
      );
    }

    if (_error != null) {
      return ListView(
        padding: const EdgeInsets.all(IronSpacing.lg),
        children: [
          AsyncErrorView(
            message: _error!,
            onRetry: _load,
          ),
        ],
      );
    }

    if (_feed.isEmpty && _templates.isEmpty) {
      return ListView(
        padding: const EdgeInsets.all(IronSpacing.lg),
        children: const [
          AsyncEmptyView(
            icon: Icons.groups_outlined,
            title: 'Comunidade vazia por enquanto',
            subtitle:
                'Ainda não há publicações ou templates. Tente novamente em instantes.',
          ),
        ],
      );
    }

    return ListView(
      padding: const EdgeInsets.all(IronSpacing.md),
      children: [
        Text(
          showGlobalRanking
              ? i18n.t('community_feed_title')
              : 'Comunidade da academia',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: IronSpacing.sm),
        if (_feed.isEmpty)
          const _EmptyCard(
            titleKey: 'community_empty_feed_title',
            subtitleKey: 'community_empty_feed_subtitle',
          ),
        for (final item in _feed) _FeedCard(item: item),
        const SizedBox(height: IronSpacing.lg),
        Text(
          showGlobalChallenges
              ? i18n.t('community_templates_title')
              : 'Templates da academia',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: IronSpacing.sm),
        if (_templates.isEmpty)
          const _EmptyCard(
            titleKey: 'community_empty_templates_title',
            subtitleKey: 'community_empty_templates_subtitle',
          ),
        for (final template in _templates)
          _TemplateCard(
            item: template,
            isBusy: _usingTemplateId == (template['id']?.toString() ?? ''),
            onUse: () => _useTemplate(template),
          ),
      ],
    );
  }

  Future<void> _load() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    final session = ref.read(authSessionProvider);
    final token = session?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();

    if (token.isEmpty || baseUrl.isEmpty) {
      setState(() {
        _isLoading = false;
        _error = 'Você precisa estar logado para acessar a comunidade.';
      });
      return;
    }

    final headers = {
      'Authorization': 'Bearer $token',
      'Content-Type': 'application/json',
    };

    final tenant = ref.read(tenantConfigProvider);
    final feedScope = tenant.features.showGlobalRanking ? 'global' : 'gym';
    final templatesScope =
        tenant.features.showGlobalChallenges ? 'global' : 'gym';
    final branding = ref.read(runtimeBrandingProvider);
    final gymId = (branding.gymId ?? tenant.academyId ?? '').toString().trim();
    final gymParam = gymId.isNotEmpty ? '&gym_id=$gymId' : '';

    try {
      final feedUri = _buildUri(
        baseUrl,
        '/social/feed?filter=trending&limit=20&scope=$feedScope',
      );
      final templatesUri = _buildUri(
        baseUrl,
        '/community/templates?sort=popular&limit=20&scope=$templatesScope$gymParam',
      );

      final responses = await Future.wait([
        http.get(feedUri, headers: headers),
        http.get(templatesUri, headers: headers),
      ]);

      final feedResponse = responses[0];
      final templatesResponse = responses[1];

      if (feedResponse.statusCode != 200 ||
          templatesResponse.statusCode != 200) {
        if (!mounted) return;
        setState(() {
          _isLoading = false;
          _error = 'Falha ao carregar dados da comunidade.';
        });
        return;
      }

      final feedBody = jsonDecode(feedResponse.body);
      final templatesBody = jsonDecode(templatesResponse.body);
      final feedData = _extractList(feedBody);
      final templatesData = _extractList(templatesBody);

      if (!mounted) return;
      setState(() {
        _feed = feedData;
        _templates = templatesData;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _error = 'Erro de conexão com a comunidade: $e';
      });
    }
  }

  Future<void> _useTemplate(Map<String, dynamic> template) async {
    final templateId = template['id']?.toString() ?? '';
    if (templateId.isEmpty) return;

    final session = ref.read(authSessionProvider);
    final token = session?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      _showSnack('Faça login para usar templates da comunidade.');
      return;
    }

    setState(() => _usingTemplateId = templateId);

    try {
      final uri = _buildUri(baseUrl, '/community/templates/$templateId/clone');
      final response = await http.post(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
      if (response.statusCode != 200) {
        _showSnack('Falha ao clonar template (HTTP ${response.statusCode}).');
        return;
      }

      final decoded = jsonDecode(response.body);
      final cloned = _extractMap(decoded);
      final payload = _extractMap(cloned['payload']);
      final name = (cloned['name'] ?? template['name'] ?? 'Treino').toString();
      final description =
          (cloned['description'] ?? template['description'])?.toString();

      final exercises = await _resolveTemplateExercises(payload);
      final hasSourceExercises = (payload['exercises'] is List &&
              (payload['exercises'] as List).isNotEmpty) ||
          (payload['blocks'] is List && (payload['blocks'] as List).isNotEmpty);
      if (exercises.isEmpty && hasSourceExercises) {
        _showSnack(
            'Nenhum exercício compatível encontrado. Sincronize a biblioteca e tente novamente.');
        return;
      }

      final templateRepo = ref.read(workoutTemplateRepositoryProvider);
      final createdResult = await templateRepo.createTemplate(
        name: name,
        description: description,
        exercises: exercises,
      );

      createdResult.fold(
        (failure) =>
            _showSnack('Falha ao salvar treino local: ${failure.message}'),
        (createdTemplate) async {
          _showSnack('Treino importado com sucesso.');
          if (!mounted) return;
          final startNow = await showDialog<bool>(
            context: context,
            builder: (context) => AlertDialog(
              title: const Text('Template importado'),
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
                builder: (_) => ActiveWorkoutScreen(template: createdTemplate),
              ),
            );
          }
        },
      );
    } catch (e) {
      _showSnack('Erro ao importar template: $e');
    } finally {
      if (mounted) {
        setState(() => _usingTemplateId = null);
      }
    }
  }

  Future<List<TemplateExercise>> _resolveTemplateExercises(
    Map<String, dynamic> payload,
  ) async {
    final exerciseRepo = ref.read(exerciseRepositoryProvider);
    final knownExercises = await exerciseRepo.getAllExercises();
    final byId = {for (final ex in knownExercises) ex.id: ex.id};
    final byName = {
      for (final ex in knownExercises) _normalize(ex.name): ex.id,
    };

    final candidates = <Map<String, dynamic>>[];

    final rawExercises = payload['exercises'];
    if (rawExercises is List) {
      for (var i = 0; i < rawExercises.length; i++) {
        final raw = rawExercises[i];
        if (raw is Map) {
          final entry = raw.cast<String, dynamic>();
          candidates.add({
            'exercise_id': entry['exercise_id']?.toString(),
            'exercise_name':
                (entry['exercise_name'] ?? entry['name'])?.toString(),
            'order_index': _toInt(entry['order_index']) ?? i,
            'default_weight': _toDouble(entry['default_weight']),
            'default_reps': _toInt(entry['default_reps'] ?? entry['reps']),
            'default_sets': _toInt(entry['default_sets'] ?? entry['sets']),
          });
        }
      }
    }

    final blocks = payload['blocks'];
    if (blocks is List) {
      var idx = candidates.length;
      for (final block in blocks) {
        if (block is! Map) continue;
        final blockMap = block.cast<String, dynamic>();
        final exItems = blockMap['exercises'];
        if (exItems is! List) continue;
        for (final item in exItems) {
          if (item is String) {
            candidates.add({
              'exercise_id': item,
              'order_index': idx++,
            });
            continue;
          }
          if (item is Map) {
            final entry = item.cast<String, dynamic>();
            candidates.add({
              'exercise_id': entry['exercise_id']?.toString(),
              'exercise_name': entry['name']?.toString(),
              'order_index': _toInt(entry['order_index']) ?? idx++,
              'default_weight': _toDouble(entry['default_weight']),
              'default_reps': _toInt(entry['default_reps'] ?? entry['reps']),
              'default_sets': _toInt(entry['default_sets'] ?? entry['sets']),
            });
          }
        }
      }
    }

    final output = <TemplateExercise>[];
    final seen = <String>{};
    for (var i = 0; i < candidates.length; i++) {
      final item = candidates[i];
      final rawId = item['exercise_id']?.toString();
      final rawName = item['exercise_name']?.toString();
      String? exerciseId;

      if (rawId != null && byId.containsKey(rawId)) {
        exerciseId = rawId;
      }
      if (exerciseId == null && rawName != null) {
        exerciseId = byName[_normalize(rawName)];
      }
      // Fuzzy: any local exercise whose name contains a key word from rawName
      if (exerciseId == null && rawName != null) {
        final words =
            _normalize(rawName).split(' ').where((w) => w.length > 3).toList();
        for (final entry in byName.entries) {
          if (words.any((w) => entry.key.contains(w))) {
            exerciseId = entry.value;
            break;
          }
        }
      }
      if (exerciseId == null || seen.contains(exerciseId)) continue;
      seen.add(exerciseId);

      output.add(
        TemplateExercise(
          id: 'tmp_${DateTime.now().microsecondsSinceEpoch}_$i',
          templateId: '',
          exerciseId: exerciseId,
          orderIndex: _toInt(item['order_index']) ?? output.length,
          defaultWeightKg: _toDouble(item['default_weight']),
          defaultReps: _toInt(item['default_reps']),
          defaultSets: _toInt(item['default_sets']),
        ),
      );
    }

    return output;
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

  String _normalize(String text) => text.trim().toLowerCase();

  int? _toInt(dynamic value) {
    if (value == null) return null;
    if (value is int) return value;
    if (value is num) return value.toInt();
    if (value is String) {
      final direct = int.tryParse(value.trim());
      if (direct != null) return direct;
      final match = RegExp(r'(\\d+)').firstMatch(value);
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

  void _showSnack(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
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

  List<Map<String, dynamic>> _extractList(dynamic decoded) {
    if (decoded is Map<String, dynamic>) {
      final wrapped = decoded['data'];
      if (wrapped is List) {
        return wrapped
            .whereType<Map>()
            .map((e) => e.cast<String, dynamic>())
            .toList();
      }
    }
    if (decoded is List) {
      return decoded
          .whereType<Map>()
          .map((e) => e.cast<String, dynamic>())
          .toList();
    }
    return const [];
  }
}

class _FeedCard extends StatelessWidget {
  final Map<String, dynamic> item;

  const _FeedCard({required this.item});

  @override
  Widget build(BuildContext context) {
    final user = (item['user'] as Map?)?.cast<String, dynamic>() ?? {};
    final workout = (item['workout'] as Map?)?.cast<String, dynamic>() ?? {};
    final caption = (item['caption'] ?? '').toString();
    final likes = (item['likes_count'] ?? 0).toString();
    final imageUrl = item['image_url']?.toString();

    return Card(
      margin: const EdgeInsets.only(bottom: IronSpacing.sm),
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // ── Photo (when present) ──
          if (imageUrl != null && imageUrl.isNotEmpty)
            CachedNetworkImage(
              imageUrl: imageUrl,
              height: 200,
              width: double.infinity,
              fit: BoxFit.cover,
              placeholder: (_, __) => Container(
                height: 200,
                color: IronColors.border,
                child: const Center(child: CircularProgressIndicator()),
              ),
              errorWidget: (_, __, ___) => Container(
                height: 120,
                color: IronColors.border,
                child: const Center(
                  child: Icon(Icons.fitness_center,
                      color: IronColors.textTertiary),
                ),
              ),
            ),

          Padding(
            padding: const EdgeInsets.all(IronSpacing.md),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  user['name']?.toString() ?? 'Usuário',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                const SizedBox(height: 4),
                Text(
                  workout['name']?.toString() ?? 'Treino',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
                if (caption.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Text(
                    caption,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
                const SizedBox(height: 8),
                Row(
                  children: [
                    const Icon(Icons.favorite_outline, size: 16),
                    const SizedBox(width: 6),
                    Text('$likes curtidas'),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _TemplateCard extends StatelessWidget {
  final Map<String, dynamic> item;
  final VoidCallback onUse;
  final bool isBusy;

  const _TemplateCard({
    required this.item,
    required this.onUse,
    this.isBusy = false,
  });

  @override
  Widget build(BuildContext context) {
    final author = (item['author'] as Map?)?.cast<String, dynamic>() ?? {};
    final name = (item['name'] ?? 'Template').toString();
    final description = (item['description'] ?? '').toString();
    final uses = (item['uses_count'] ?? 0).toString();
    final illustration = (item['illustration_image'] ?? '').toString();

    return Card(
      margin: const EdgeInsets.only(bottom: IronSpacing.sm),
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.sm),
        child: Row(
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(10),
              child: illustration.isNotEmpty
                  ? CachedNetworkImage(
                      imageUrl: illustration,
                      width: 56,
                      height: 56,
                      fit: BoxFit.cover,
                      placeholder: (_, __) => Container(
                        width: 56,
                        height: 56,
                        color: IronColors.border,
                      ),
                      errorWidget: (_, __, ___) => Container(
                        width: 56,
                        height: 56,
                        color: IronColors.border,
                        child: const Icon(
                          Icons.fitness_center,
                          color: IronColors.textTertiary,
                          size: 18,
                        ),
                      ),
                    )
                  : Container(
                      width: 56,
                      height: 56,
                      color: IronColors.border,
                      child: const Icon(
                        Icons.fitness_center,
                        color: IronColors.textTertiary,
                        size: 18,
                      ),
                    ),
            ),
            const SizedBox(width: IronSpacing.sm),
            Expanded(
              child: ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(name),
                subtitle: Text(
                  description.isEmpty
                      ? 'Por ${author['name'] ?? 'autor'} • $uses usos'
                      : '$description\nPor ${author['name'] ?? 'autor'} • $uses usos',
                ),
                isThreeLine: description.isNotEmpty,
              ),
            ),
            const SizedBox(width: IronSpacing.sm),
            FilledButton.icon(
              onPressed: isBusy ? null : onUse,
              icon: isBusy
                  ? const SizedBox(
                      width: 14,
                      height: 14,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.download_done_outlined),
              label: Text(isBusy ? 'Importando' : 'Usar'),
            ),
          ],
        ),
      ),
    );
  }
}

class _EmptyCard extends StatelessWidget {
  final String titleKey;
  final String subtitleKey;

  const _EmptyCard({
    required this.titleKey,
    required this.subtitleKey,
  });

  @override
  Widget build(BuildContext context) {
    final i18n = AppI18n.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(i18n.t(titleKey),
                style: Theme.of(context).textTheme.titleSmall),
            const SizedBox(height: 4),
            Text(
              i18n.t(subtitleKey),
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: IronColors.textSecondary,
                  ),
            ),
          ],
        ),
      ),
    );
  }
}
