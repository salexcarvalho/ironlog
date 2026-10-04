import 'package:dartz/dartz.dart';

import '../../core/errors/failures.dart';

/// Sync conflict resolution strategies.
enum ConflictResolution {
  /// Use local data (overwrite server)
  useLocal,
  /// Use server data (overwrite local)
  useServer,
  /// Merge both (keep most recent changes)
  merge,
  /// Manual resolution (prompt user)
  manual,
}

/// Represents a sync conflict between local and server data.
class SyncConflict {

  const SyncConflict({
    required this.entityId,
    required this.entityType,
    required this.localData,
    required this.serverData,
    required this.localTimestamp,
    required this.serverTimestamp,
  });
  final String entityId;
  final String entityType;
  final Map<String, dynamic> localData;
  final Map<String, dynamic> serverData;
  final DateTime localTimestamp;
  final DateTime serverTimestamp;

  /// Check if local data is newer.
  bool get isLocalNewer => localTimestamp.isAfter(serverTimestamp);

  /// Check if server data is newer.
  bool get isServerNewer => serverTimestamp.isAfter(localTimestamp);
}

/// Service for resolving sync conflicts.
///
/// **Ainda não está ligado a nada.** `CloudSyncService.push` recebe a lista de
/// `conflicts` do servidor e só a conta; `resolveConflict` existe no serviço e
/// é chamado de lugar nenhum. Estes testes fixam o contrato para quem for
/// ligar — as regras aqui precisam concordar com as do servidor em
/// `_process_gamification_op`, e uma delas não concordava.
class SyncConflictResolver {
  /// Resolve a single conflict automatically based on strategy.
  Either<Failure, Map<String, dynamic>> resolve(
    SyncConflict conflict,
    ConflictResolution strategy,
  ) {
    switch (strategy) {
      case ConflictResolution.useLocal:
        return Right(conflict.localData);

      case ConflictResolution.useServer:
        return Right(conflict.serverData);

      case ConflictResolution.merge:
        return _mergeConflict(conflict);

      case ConflictResolution.manual:
        return const Left(ValidationFailure('Manual resolution required'));
    }
  }

  /// Merge conflict by keeping the most recent value for each field.
  Either<Failure, Map<String, dynamic>> _mergeConflict(SyncConflict conflict) {
    final merged = <String, dynamic>{};

    // Start with server data
    merged.addAll(conflict.serverData);

    // Override with local data if newer
    if (conflict.isLocalNewer) {
      merged.addAll(conflict.localData);
    }

    // For specific entities, apply custom merge logic
    switch (conflict.entityType) {
      case 'workout_session':
        return _mergeWorkoutSession(conflict, merged);
      case 'workout_template':
        return _mergeWorkoutTemplate(conflict, merged);
      case 'streak':
        return _mergeStreak(conflict, merged);
      default:
        return Right(merged);
    }
  }

  Either<Failure, Map<String, dynamic>> _mergeWorkoutSession(
    SyncConflict conflict,
    Map<String, dynamic> merged,
  ) {
    // Numa sessão já registrada, perder série é perda de dado do usuário —
    // então fica a lista mais completa, venha de que lado vier.
    final localExercises = conflict.localData['exercises'] as List? ?? [];
    final serverExercises = conflict.serverData['exercises'] as List? ?? [];

    // A atribuição é incondicional de propósito. O merge genérico acima já
    // sobrescreveu `exercises` com o lado mais novo; corrigir só quando a
    // lista local é maior deixava passar o caso inverso — local mais novo e
    // mais curto apagava a lista maior do servidor, o oposto do pretendido.
    merged['exercises'] =
        localExercises.length >= serverExercises.length ? localExercises : serverExercises;

    // Keep the higher volume
    final localVolume = (conflict.localData['total_volume_kg'] as num?)?.toDouble() ?? 0;
    final serverVolume = (conflict.serverData['total_volume_kg'] as num?)?.toDouble() ?? 0;
    merged['total_volume_kg'] = localVolume > serverVolume ? localVolume : serverVolume;

    return Right(merged);
  }

  Either<Failure, Map<String, dynamic>> _mergeWorkoutTemplate(
    SyncConflict conflict,
    Map<String, dynamic> merged,
  ) {
    // For templates, keep the most recent exercise list
    final localExercises = conflict.localData['exercises'] as List? ?? [];
    final serverExercises = conflict.serverData['exercises'] as List? ?? [];

    merged['exercises'] = conflict.isLocalNewer ? localExercises : serverExercises;

    return Right(merged);
  }

  Either<Failure, Map<String, dynamic>> _mergeStreak(
    SyncConflict conflict,
    Map<String, dynamic> merged,
  ) {
    // A sequência atual segue o lado mais recente, não o maior.
    //
    // Pegar o maior a tornava inquebrável: quem perdesse um dia continuaria
    // exibindo a sequência antiga para sempre, porque o valor menor (o
    // correto) nunca ganharia do maior (o obsoleto). É também o oposto da
    // regra do servidor em `_upsert_user_streak`, que aceita a queda.
    final localCurrent = conflict.localData['current_streak'] as int? ?? 0;
    final serverCurrent = conflict.serverData['current_streak'] as int? ?? 0;
    merged['current_streak'] = conflict.isLocalNewer ? localCurrent : serverCurrent;

    // O recorde é histórico: esse sim nunca diminui, e leva em conta a atual
    // recém-resolvida — uma sequência em curso pode já ter passado o recorde.
    final localLongest = conflict.localData['longest_streak'] as int? ?? 0;
    final serverLongest = conflict.serverData['longest_streak'] as int? ?? 0;
    merged['longest_streak'] = [
      localLongest,
      serverLongest,
      merged['current_streak'] as int,
    ].reduce((a, b) => a > b ? a : b);

    return Right(merged);
  }

  /// Batch resolve multiple conflicts.
  Future<Either<Failure, List<Map<String, dynamic>>>> resolveBatch(
    List<SyncConflict> conflicts,
    ConflictResolution strategy,
  ) async {
    final resolved = <Map<String, dynamic>>[];

    for (final conflict in conflicts) {
      final result = resolve(conflict, strategy);
      if (result.isLeft()) {
        return Left(result.fold((l) => l, (r) => const DatabaseFailure('Unexpected success')));
      }
      resolved.add(result.fold((l) => throw l, (r) => r));
    }

    return Right(resolved);
  }
}
