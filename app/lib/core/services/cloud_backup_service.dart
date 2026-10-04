import 'package:dartz/dartz.dart';
import 'package:drift/drift.dart';

import '../../features/gamification/domain/entities/gamification.dart';
import '../../features/workouts/domain/entities/workout_session.dart';
import '../../features/workouts/domain/entities/workout_template.dart';
import '../../shared/database/app_database.dart' as db;
import '../errors/failures.dart';
import 'cloud_sync_service.dart';

/// Envia para a nuvem o que ainda só existe no aparelho.
///
/// `CloudSyncService.push` estava escrito, testado e sem nenhum chamador: o app
/// só usava `initialize` e `pull`. Na prática o backup era de mão única — o
/// aparelho sabia restaurar da nuvem uma nuvem que nunca recebia nada, e quem
/// trocava de celular encontrava a conta vazia.
///
/// O que este serviço acrescenta ao `push` é a parte que decide **o que**
/// enviar e **o que fazer com a resposta**:
///
/// - envia só as sessões com `is_synced = false`. Reenviar o histórico inteiro
///   a cada treino cresce sem limite e, no servidor, `create` de uma sessão que
///   já existe é tratado como retry — o dado não muda, mas o tráfego sim;
/// - marca como sincronizada apenas a sessão que o servidor aceitou. Marcar
///   tudo ao ver HTTP 200 perderia em silêncio o que voltou com `status`
///   diferente de `ok`, e essa sessão nunca mais seria tentada.
///
/// Os modelos vão inteiros toda vez: eles não têm coluna de sincronização e o
/// servidor os grava por `upsert`, então reenviar é idempotente e barato (um
/// usuário tem dezenas de modelos, não milhares de treinos).
class CloudBackupResult {
  const CloudBackupResult({
    required this.enviadas,
    required this.recusadas,
    required this.modelos,
  });

  /// Sessões que o servidor aceitou e que já foram marcadas no banco local.
  final int enviadas;

  /// Sessões recusadas — continuam pendentes e vão de novo no próximo backup.
  final int recusadas;
  final int modelos;

  bool get semNadaParaEnviar => enviadas == 0 && recusadas == 0 && modelos == 0;
}

class CloudBackupService {
  CloudBackupService(this._db, {CloudSyncService? sync})
      : _sync = sync ?? CloudSyncService();

  final db.AppDatabase _db;
  final CloudSyncService _sync;

  /// Envia o pendente. Não lança: quem chama é fluxo de UI e backup que falha
  /// não pode derrubar o registro do treino, que já está salvo localmente.
  Future<Either<Failure, CloudBackupResult>> enviarPendentes() async {
    if (!_sync.isSyncEnabled) {
      return const Left(PremiumRequiredFailure());
    }

    try {
      final sessoes = await _sessoesPendentes();
      final modelos = await _modelos();
      final streak = await _streak();
      final level = await _level();

      if (sessoes.isEmpty && modelos.isEmpty && streak == null && level == null) {
        return const Right(CloudBackupResult(enviadas: 0, recusadas: 0, modelos: 0));
      }

      final resultado = await _sync.push(
        sessions: sessoes,
        templates: modelos,
        streak: streak,
        level: level,
      );

      // O tipo é explícito porque os dois ramos devolvem `Future`: sem ele, a
      // inferência do `fold` cai para o supertipo comum e o retorno deixa de
      // casar com a assinatura.
      return resultado.fold<Future<Either<Failure, CloudBackupResult>>>(
        (falha) async => Left(falha),
        (envio) async {
          final aceitas = sessoes
              .where((s) => !envio.rejectedIds.contains(s.id))
              .map((s) => s.id)
              .toList();
          await _marcarSincronizadas(aceitas);
          return Right(
            CloudBackupResult(
              enviadas: aceitas.length,
              recusadas: sessoes.length - aceitas.length,
              modelos: modelos.length,
            ),
          );
        },
      );
    } catch (e) {
      return Left(DatabaseFailure('Backup para a nuvem falhou: $e'));
    }
  }

  Future<void> _marcarSincronizadas(List<String> ids) async {
    if (ids.isEmpty) return;
    await (_db.update(_db.workoutSessions)..where((t) => t.id.isIn(ids)))
        .write(const db.WorkoutSessionsCompanion(isSynced: Value(true)));
  }

  Future<List<WorkoutSession>> _sessoesPendentes() async {
    final linhas = await (_db.select(_db.workoutSessions)
          ..where((t) => t.isSynced.equals(false))
          ..orderBy([(t) => OrderingTerm(expression: t.startedAt)]))
        .get();

    final sessoes = <WorkoutSession>[];
    for (final linha in linhas) {
      final exercicios = await (_db.select(_db.workoutSessionExercises)
            ..where((t) => t.sessionId.equals(linha.id))
            ..orderBy([(t) => OrderingTerm(expression: t.orderIndex)]))
          .get();

      sessoes.add(
        WorkoutSession(
          id: linha.id,
          userId: linha.userId,
          templateId: linha.templateId,
          name: linha.name,
          startedAt: linha.startedAt,
          finishedAt: linha.finishedAt,
          durationMinutes: linha.durationMinutes,
          totalVolumeKg: linha.totalVolumeKg,
          notes: linha.notes,
          isSynced: linha.isSynced,
          exercises: exercicios
              .map(
                (e) => SessionExercise(
                  id: e.id,
                  sessionId: e.sessionId,
                  exerciseId: e.exerciseId,
                  weightKg: e.weightKg,
                  reps: e.reps,
                  sets: e.sets,
                  orderIndex: e.orderIndex,
                  notes: e.notes,
                  isCompleted: e.isCompleted,
                ),
              )
              .toList(),
        ),
      );
    }
    return sessoes;
  }

  Future<List<WorkoutTemplate>> _modelos() async {
    final linhas = await _db.select(_db.workoutTemplates).get();

    final modelos = <WorkoutTemplate>[];
    for (final linha in linhas) {
      final exercicios = await (_db.select(_db.workoutTemplateExercises)
            ..where((t) => t.templateId.equals(linha.id))
            ..orderBy([(t) => OrderingTerm(expression: t.orderIndex)]))
          .get();

      modelos.add(
        WorkoutTemplate(
          id: linha.id,
          userId: linha.userId,
          name: linha.name,
          description: linha.description,
          createdAt: linha.createdAt,
          updatedAt: linha.updatedAt,
          exercises: exercicios
              .map(
                (e) => TemplateExercise(
                  id: e.id,
                  templateId: e.templateId,
                  exerciseId: e.exerciseId,
                  orderIndex: e.orderIndex,
                  defaultWeightKg: e.defaultWeightKg,
                  defaultReps: e.defaultReps,
                  defaultSets: e.defaultSets,
                ),
              )
              .toList(),
        ),
      );
    }
    return modelos;
  }

  /// Nulo quando o aparelho ainda não tem sequência gravada. Enviar um zero
  /// nesse caso apagaria a sequência corrente na nuvem — é exatamente o estado
  /// de quem acabou de instalar o app e ainda não restaurou.
  Future<Streak?> _streak() async {
    final linha = await (_db.select(_db.streaks)..limit(1)).getSingleOrNull();
    if (linha == null) return null;
    return Streak(
      id: linha.id,
      userId: linha.userId,
      currentStreak: linha.currentStreak,
      longestStreak: linha.longestStreak,
      lastWorkoutDate: linha.lastWorkoutDate,
      updatedAt: linha.updatedAt,
    );
  }

  Future<UserLevel?> _level() async {
    final linha = await (_db.select(_db.userLevels)..limit(1)).getSingleOrNull();
    if (linha == null) return null;
    return UserLevel(
      id: linha.id,
      userId: linha.userId,
      level: linha.level,
      xp: linha.xp,
      title: linha.title,
      updatedAt: linha.updatedAt,
    );
  }
}
