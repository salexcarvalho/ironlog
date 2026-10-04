import 'dart:convert';

import 'package:dartz/dartz.dart';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../../features/gamification/domain/entities/gamification.dart';
import '../../features/workouts/domain/entities/workout_session.dart';
import '../../features/workouts/domain/entities/workout_template.dart';
import '../errors/failures.dart';

/// Cloud sync service — handles backup and sync with cloud API.
///
/// Production implementation with real API calls.
class CloudSyncService {
  factory CloudSyncService() => _instance;
  CloudSyncService._internal();
  static final CloudSyncService _instance = CloudSyncService._internal();

  String? _baseUrl;
  String? _authToken;
  bool _isSyncEnabled = false;
  DateTime? _lastSyncAt;

  /// Cliente HTTP. As chamadas eram estáticas (`http.post`), o que deixava os
  /// 315 statements deste arquivo impossíveis de exercitar sem rede — daí a
  /// cobertura zerada de um serviço que mexe em dado de usuário.
  http.Client _client = http.Client();

  @visibleForTesting
  // ignore: use_setters_to_change_properties
  void setClientForTesting(http.Client client) {
    _client = client;
  }

  /// Zera o estado do singleton entre testes.
  @visibleForTesting
  void resetForTesting() {
    _baseUrl = null;
    _authToken = null;
    _isSyncEnabled = false;
    _lastSyncAt = null;
    _client = http.Client();
  }

  /// Initialize sync service with API base URL and auth token.
  Future<void> initialize({
    required String baseUrl,
    required String authToken,
    required bool isPremium,
  }) async {
    _baseUrl = baseUrl;
    _authToken = authToken;
    _isSyncEnabled = isPremium; // Only premium users can sync
  }

  /// Check if sync is enabled.
  bool get isSyncEnabled => _isSyncEnabled && _baseUrl != null && _authToken != null;

  /// Get last sync timestamp.
  DateTime? get lastSyncAt => _lastSyncAt;

  /// Push local changes to cloud.
  ///
  /// `streak` e `level` são opcionais porque nem todo aparelho tem progressão
  /// para enviar. Eram obrigatórios, e um aparelho recém-instalado — que ainda
  /// não restaurou — mandava sequência zerada, sobrescrevendo na nuvem a
  /// sequência corrente de quem estava treinando havia semanas.
  Future<Either<Failure, SyncResult>> push({
    required List<WorkoutSession> sessions,
    required List<WorkoutTemplate> templates,
    Streak? streak,
    UserLevel? level,
  }) async {
    if (!isSyncEnabled) {
      return const Left(PremiumRequiredFailure());
    }

    try {
      final operations = <Map<String, dynamic>>[];

      // Add sessions
      for (final session in sessions) {
        operations.add({
          'type': 'create',
          'entity': 'workout_session',
          'id': session.id,
          'data': _sessionToMap(session),
          'local_timestamp': DateTime.now().toIso8601String(),
        });
      }

      // Add templates
      for (final template in templates) {
        operations.add({
          'type': 'create',
          'entity': 'workout_template',
          'id': template.id,
          'data': _templateToMap(template),
          'local_timestamp': DateTime.now().toIso8601String(),
        });
      }

      // Add streak
      if (streak != null) {
        operations.add({
          'type': 'update',
          'entity': 'streak',
          'id': streak.id,
          'data': {
            'current_streak': streak.currentStreak,
            'longest_streak': streak.longestStreak,
            'last_workout_date': streak.lastWorkoutDate?.toIso8601String(),
          },
          'local_timestamp': DateTime.now().toIso8601String(),
        });
      }

      // O nível vinha como parâmetro obrigatório de `push` e nunca era
      // enviado: XP e nível não saíam do aparelho. Quem reinstalava o app ou
      // trocava de celular perdia a progressão inteira.
      if (level != null) {
        operations.add({
          'type': 'update',
          'entity': 'user_level',
          'id': level.id,
          'data': _levelToMap(level),
          'local_timestamp': DateTime.now().toIso8601String(),
        });
      }

      final response = await _client.post(
        Uri.parse('$_baseUrl/sync/push'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $_authToken',
        },
        body: jsonEncode({
          'operations': operations,
          'last_sync_at': _lastSyncAt?.toIso8601String(),
        }),
      );

      if (response.statusCode == 200) {
        final corpo = _semEnvelope(jsonDecode(response.body));

        // O servidor devolve `server_timestamp` justamente para ser o corte do
        // próximo `pull`. Usar o relógio do aparelho fazia a sincronização
        // depender de o celular estar com a hora certa: adiantado, o `pull`
        // seguinte pedia mudanças "a partir do futuro" e o aparelho nunca
        // recebia o que os outros enviaram.
        _lastSyncAt = _horaDoServidor(corpo) ?? DateTime.now();

        // `synced` traz um item por operação, com `status`. O que falhou vinha
        // sendo contado como enviado: o app dizia "tudo certo" e o treino
        // ficava só no aparelho. O item não diz a entidade, então o cruzamento
        // é pelo `local_id`, que é o próprio id do que foi enviado.
        final recusados = _idsRecusados(corpo);
        final sessoesRecusadas = sessions.where((s) => recusados.contains(s.id)).length;
        final modelosRecusados = templates.where((t) => recusados.contains(t.id)).length;

        return Right(SyncResult(
          syncedSessions: sessions.length - sessoesRecusadas,
          syncedTemplates: templates.length - modelosRecusados,
          conflicts: _quantidade(corpo['conflicts']),
          failed: recusados.length,
          rejectedIds: recusados,
          lastSyncAt: _lastSyncAt!,
        ));
      } else {
        return Left(DatabaseFailure('Sync failed: ${response.statusCode}'));
      }
    } catch (e) {
      return Left(DatabaseFailure('Sync failed: $e'));
    }
  }

  /// Pull cloud changes to local.
  ///
  /// `limit` e `cursor` pedem uma página em vez do histórico inteiro. Sem eles
  /// o servidor devolve tudo numa resposta só — o que era o único
  /// comportamento possível enquanto `has_more` vinha fixo em `false`.
  ///
  /// `atualizarCorte` fica em `false` nas páginas seguintes: o corte do próximo
  /// sync tem de ser o instante da **primeira** página. Carimbar o da última
  /// pularia o que entrou no servidor enquanto a paginação corria.
  Future<Either<Failure, Map<String, dynamic>>> pull({
    DateTime? lastSyncAt,
    int? limit,
    String? cursor,
    bool atualizarCorte = true,
  }) async {
    if (!isSyncEnabled) {
      return const Left(PremiumRequiredFailure());
    }

    try {
      final uri = Uri.parse('$_baseUrl/sync/pull').replace(
        queryParameters: {
          if (lastSyncAt != null) 'last_sync_at': lastSyncAt.toIso8601String(),
          if (limit != null) 'limit': '$limit',
          if (cursor != null) 'cursor': cursor,
        },
      );

      final response = await _client.get(
        uri,
        headers: {
          'Authorization': 'Bearer $_authToken',
        },
      );

      if (response.statusCode == 200) {
        final corpo = _semEnvelope(jsonDecode(response.body));
        if (atualizarCorte) {
          _lastSyncAt = _horaDoServidor(corpo) ?? DateTime.now();
        }
        return Right(corpo);
      } else {
        return Left(DatabaseFailure('Pull failed: ${response.statusCode}'));
      }
    } catch (e) {
      return Left(DatabaseFailure('Pull failed: $e'));
    }
  }

  /// Perform full sync (push + pull).
  Future<Either<Failure, SyncResult>> sync({
    required List<WorkoutSession> sessions,
    required List<WorkoutTemplate> templates,
    required Streak streak,
    required UserLevel level,
  }) async {
    // O corte tem de ser lido ANTES do push: `push` carimba `_lastSyncAt` com
    // o instante atual em caso de sucesso, e usar esse valor no `pull` seguinte
    // pediria ao servidor as mudanças "desde agora" — o aparelho enviaria os
    // treinos e nunca receberia os dos outros aparelhos da mesma conta.
    final cursorAnterior = _lastSyncAt;

    // Push first
    final pushResult = await push(
      sessions: sessions,
      templates: templates,
      streak: streak,
      level: level,
    );

    if (pushResult.isLeft()) {
      return pushResult;
    }

    // Then pull
    final pullResult = await pull(lastSyncAt: cursorAnterior);

    if (pullResult.isLeft()) {
      return Left(pullResult.fold((l) => l, (r) => const DatabaseFailure('Pull returned unexpected data')));
    }

    return pushResult;
  }

  /// Resolve a sync conflict.
  Future<Either<Failure, void>> resolveConflict({
    required String entityId,
    required String entityType,
    required String resolution, // 'local' | 'server' | 'custom'
    Map<String, dynamic>? customData,
  }) async {
    if (!isSyncEnabled) {
      return const Left(PremiumRequiredFailure());
    }

    try {
      final response = await _client.post(
        Uri.parse('$_baseUrl/sync/resolve'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $_authToken',
        },
        body: jsonEncode({
          'entity': entityType,
          'id': entityId,
          'resolution': resolution,
          'custom_data': customData,
        }),
      );

      if (response.statusCode == 200) {
        return const Right(null);
      } else {
        return Left(DatabaseFailure('Resolve failed: ${response.statusCode}'));
      }
    } catch (e) {
      return Left(DatabaseFailure('Resolve failed: $e'));
    }
  }

  /// Export data as JSON for backup.
  String exportToJson({
    required List<WorkoutSession> sessions,
    required List<WorkoutTemplate> templates,
    required Streak streak,
    required UserLevel level,
  }) {
    final data = {
      'version': '1.0',
      'exported_at': DateTime.now().toIso8601String(),
      'sessions': sessions.map(_sessionToMap).toList(),
      'templates': templates.map(_templateToMap).toList(),
      'streak': _streakToMap(streak),
      'level': _levelToMap(level),
    };

    return jsonEncode(data);
  }

  /// Toda resposta da API vem em `{success, data, meta}`. O `pull` já
  /// desembrulhava; o `push` lia do topo e por isso nunca via conflito —
  /// `data['conflicts']` era sempre nulo, e o `?? 0` transformava isso em
  /// "nenhum conflito".
  Map<String, dynamic> _semEnvelope(dynamic corpo) {
    if (corpo is! Map<String, dynamic>) return const {};
    final interno = corpo['data'];
    if (interno is Map<String, dynamic>) return interno;
    return corpo;
  }

  DateTime? _horaDoServidor(Map<String, dynamic> corpo) {
    final bruto = corpo['server_timestamp'];
    if (bruto is! String) return null;
    return DateTime.tryParse(bruto);
  }

  int _quantidade(dynamic lista) => lista is List ? lista.length : 0;

  /// `SyncedItem.status` é `Literal["ok", "conflict", "error"]` no servidor.
  /// Só `ok` é aceite; `conflict` também não chegou ao banco.
  Set<String> _idsRecusados(Map<String, dynamic> corpo) {
    final itens = corpo['synced'];
    if (itens is! List) return const {};
    return itens
        .whereType<Map<String, dynamic>>()
        .where((item) => item['status'] != 'ok')
        .map((item) => item['local_id'])
        .whereType<String>()
        .toSet();
  }

  Map<String, dynamic> _sessionToMap(WorkoutSession session) {
    return {
      'id': session.id,
      'name': session.name,
      'template_id': session.templateId,
      'started_at': session.startedAt.toIso8601String(),
      'finished_at': session.finishedAt?.toIso8601String(),
      'duration_minutes': session.durationMinutes,
      'total_volume_kg': session.totalVolumeKg,
      'notes': session.notes,
      'exercises': session.exercises.map((e) => {
        'id': e.id,
        'exercise_id': e.exerciseId,
        'weight_kg': e.weightKg,
        'reps': e.reps,
        'sets': e.sets,
        'order_index': e.orderIndex,
        'notes': e.notes,
      }).toList(),
    };
  }

  Map<String, dynamic> _templateToMap(WorkoutTemplate template) {
    return {
      'id': template.id,
      'name': template.name,
      'description': template.description,
      'exercises': template.exercises.map((e) => {
        'id': e.id,
        'exercise_id': e.exerciseId,
        'order_index': e.orderIndex,
        'default_weight_kg': e.defaultWeightKg,
        'default_reps': e.defaultReps,
        'default_sets': e.defaultSets,
      }).toList(),
    };
  }

  Map<String, dynamic> _streakToMap(Streak streak) {
    return {
      'id': streak.id,
      'current_streak': streak.currentStreak,
      'longest_streak': streak.longestStreak,
      'last_workout_date': streak.lastWorkoutDate?.toIso8601String(),
    };
  }

  Map<String, dynamic> _levelToMap(UserLevel level) {
    return {
      'id': level.id,
      'level': level.level,
      'xp': level.xp,
      'title': level.title,
    };
  }
}

/// Result of a sync operation.
class SyncResult {

  const SyncResult({
    required this.syncedSessions,
    required this.syncedTemplates,
    required this.conflicts,
    required this.lastSyncAt,
    this.failed = 0,
    this.rejectedIds = const {},
  });
  final int syncedSessions;
  final int syncedTemplates;
  final int conflicts;

  /// Operações que o servidor recusou. Ficavam invisíveis: o app contava o que
  /// tinha enviado, não o que tinha sido aceito.
  final int failed;

  /// Quais foram recusadas, pelo id local. A contagem sozinha não basta para
  /// quem precisa marcar o que subiu: sem os ids, ou se marca tudo — e o
  /// recusado nunca mais é tentado — ou não se marca nada, e o aparelho reenvia
  /// o histórico inteiro a cada treino.
  final Set<String> rejectedIds;
  final DateTime lastSyncAt;
}
