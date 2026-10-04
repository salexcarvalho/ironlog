import 'package:dartz/dartz.dart';
import 'package:drift/drift.dart';

import '../../features/gamification/data/repositories/gamification_repository_impl.dart';
import '../../features/gamification/domain/repositories/gamification_repository.dart';
import '../../features/workouts/domain/entities/workout_session.dart';
import '../../shared/database/app_database.dart' as db;
import '../errors/failures.dart';
import 'cloud_sync_service.dart';

class CloudRestoreResult {

  const CloudRestoreResult({
    required this.restoredSessions,
    required this.restoredTemplates,
  });
  final int restoredSessions;
  final int restoredTemplates;
}

class CloudRestoreService {

  // O banco entra por parâmetro comum, não por `this._db`: a lista de
  // inicializadores precisa dele para montar o repositório padrão, e um campo
  // de instância não pode ser lido lá.
  CloudRestoreService(db.AppDatabase banco, {GamificationRepository? gamification})
      : _db = banco,
        _gamification = gamification ?? GamificationRepositoryImpl(banco);

  final db.AppDatabase _db;
  final GamificationRepository _gamification;

  /// Quantos treinos por requisição. O servidor devolve o histórico inteiro
  /// quando não recebe `limit`; para quem treina há anos isso é uma resposta
  /// única de megabytes, montada de uma vez dos dois lados.
  static const _porPagina = 200;

  /// Teto de páginas. O laço termina por `has_more`; esta trava existe para o
  /// caso de um servidor que responda `has_more: true` para sempre — sem ela,
  /// o app ficaria preso no restore, sem tela e sem erro.
  static const _maximoDePaginas = 100;

  Future<Either<Failure, CloudRestoreResult>> restoreFromCloud({
    required String userId,
  }) async {
    final sessions = <dynamic>[];
    final templates = <dynamic>[];
    var data = const <String, dynamic>{};

    String? cursor;
    var pagina = 0;
    while (pagina < _maximoDePaginas) {
      final pullResult = await CloudSyncService().pull(
        limit: _porPagina,
        cursor: cursor,
        // Só a primeira página carimba o corte do próximo sync.
        atualizarCorte: pagina == 0,
      );
      if (pullResult.isLeft()) {
        return pullResult.fold((failure) => Left(failure), (_) {
          return const Left(DatabaseFailure('Failed to pull cloud data'));
        });
      }

      final corpo = pullResult.getOrElse(() => const <String, dynamic>{});
      if (pagina == 0) data = corpo;

      final sessionsRaw = corpo['workout_sessions'];
      if (sessionsRaw is List) sessions.addAll(sessionsRaw);
      final templatesRaw = corpo['workout_templates'];
      if (templatesRaw is List) templates.addAll(templatesRaw);

      pagina++;
      cursor = corpo['next_cursor'] as String?;
      if (corpo['has_more'] != true || cursor == null) break;
    }

    try {
      await _db.transaction(() async {
        for (final raw in sessions) {
          if (raw is! Map<String, dynamic>) continue;
          await _upsertSession(raw, userId);
        }

        for (final raw in templates) {
          if (raw is! Map<String, dynamic>) continue;
          await _upsertTemplate(raw, userId);
        }

        // A restauração trazia treino e deixava a progressão para trás: o
        // aparelho voltava com histórico completo e sequência e nível zerados.
        // O servidor já guardava os dois; passou a devolvê-los no `pull`.
        final streakRaw = data['streak'];
        if (streakRaw is Map<String, dynamic>) {
          await _upsertStreak(streakRaw, userId);
        }

        final levelRaw = data['level'];
        if (levelRaw is Map<String, dynamic>) {
          await _upsertLevel(levelRaw, userId);
        }
      });

      // Fora do que decide o resultado: o histórico já foi gravado, e uma
      // falha ao recalcular conquistas não pode transformar um restore bem
      // sucedido em erro na tela de quem acabou de entrar.
      try {
        await _reconstituirConquistas();
      } catch (_) {
        // Silêncio proposital: ver o comentário acima.
      }

      return Right(
        CloudRestoreResult(
          restoredSessions: sessions.length,
          restoredTemplates: templates.length,
        ),
      );
    } catch (e) {
      return Left(DatabaseFailure('Cloud restore failed: $e'));
    }
  }

  Future<void> _upsertSession(Map<String, dynamic> row, String userId) async {
    final sessionId = (row['id'] ?? '').toString();
    if (sessionId.isEmpty) return;

    final startedAt = _parseDateTime(row['started_at']) ?? DateTime.now();
    final finishedAt = _parseDateTime(row['finished_at']);
    final exercisesRaw = row['exercises'];
    final exercises = exercisesRaw is List ? exercisesRaw : const [];

    await _db.into(_db.workoutSessions).insertOnConflictUpdate(
          db.WorkoutSessionsCompanion(
            id: Value(sessionId),
            userId: Value(userId),
            templateId: Value(_asNullableString(row['template_id'])),
            name: Value(_asString(row['name'], fallback: 'Treino')),
            startedAt: Value(startedAt),
            finishedAt: Value(finishedAt),
            durationMinutes: Value(_asNullableInt(row['duration_minutes'])),
            totalVolumeKg: Value(_asDouble(row['total_volume_kg'], fallback: 0)),
            notes: Value(_asNullableString(row['notes'])),
            isSynced: const Value(true),
          ),
        );

    await (_db.delete(_db.workoutSessionExercises)
          ..where((t) => t.sessionId.equals(sessionId)))
        .go();

    var index = 0;
    for (final exRaw in exercises) {
      if (exRaw is! Map<String, dynamic>) continue;
      final exerciseId = _asString(exRaw['exercise_id']);
      if (exerciseId.isEmpty) continue;
      final exerciseRowId = _asString(
        exRaw['id'],
        fallback: '${sessionId}_ex_$index',
      );

      await _db.into(_db.workoutSessionExercises).insert(
            db.WorkoutSessionExercisesCompanion.insert(
              id: exerciseRowId,
              sessionId: sessionId,
              exerciseId: exerciseId,
              orderIndex: _asInt(exRaw['order_index'], fallback: index),
              weightKg: Value(_asNullableDouble(exRaw['weight_kg'])),
              reps: Value(_asNullableInt(exRaw['reps'])),
              sets: Value(_asNullableInt(exRaw['sets'])),
              notes: Value(_asNullableString(exRaw['notes'])),
              isCompleted: Value(_asBool(exRaw['is_completed'], fallback: true)),
            ),
          );
      index++;
    }
  }

  Future<void> _upsertTemplate(Map<String, dynamic> row, String userId) async {
    final templateId = (row['id'] ?? '').toString();
    if (templateId.isEmpty) return;

    final exercisesRaw = row['exercises'];
    final exercises = exercisesRaw is List ? exercisesRaw : const [];
    final now = DateTime.now();

    await _db.into(_db.workoutTemplates).insertOnConflictUpdate(
          db.WorkoutTemplatesCompanion(
            id: Value(templateId),
            userId: Value(userId),
            name: Value(_asString(row['name'], fallback: 'Template')),
            description: Value(_asNullableString(row['description'])),
            exerciseCount: Value(exercises.length),
            createdAt: Value(_parseDateTime(row['created_at']) ?? now),
            updatedAt: Value(_parseDateTime(row['updated_at']) ?? now),
          ),
        );

    await (_db.delete(_db.workoutTemplateExercises)
          ..where((t) => t.templateId.equals(templateId)))
        .go();

    var index = 0;
    for (final exRaw in exercises) {
      if (exRaw is! Map<String, dynamic>) continue;
      final exerciseId = _asString(exRaw['exercise_id']);
      if (exerciseId.isEmpty) continue;
      final rowId = _asString(
        exRaw['id'],
        fallback: '${templateId}_ex_$index',
      );

      await _db.into(_db.workoutTemplateExercises).insert(
            db.WorkoutTemplateExercisesCompanion.insert(
              id: rowId,
              templateId: templateId,
              exerciseId: exerciseId,
              orderIndex: _asInt(exRaw['order_index'], fallback: index),
              defaultWeightKg: Value(_asNullableDouble(exRaw['default_weight_kg'])),
              defaultReps: Value(_asNullableInt(exRaw['default_reps'])),
              defaultSets: Value(_asNullableInt(exRaw['default_sets'])),
            ),
          );
      index++;
    }
  }

  /// As duas tabelas têm `UNIQUE(user_id)` mas a chave primária é o `id`, e o
  /// id que vem do servidor não é necessariamente o que está gravado aqui.
  /// `insertOnConflictUpdate` resolveria pelo `id` e esbarraria no UNIQUE, então
  /// a linha do usuário sai antes de entrar a do servidor.
  Future<void> _upsertStreak(Map<String, dynamic> row, String userId) async {
    await (_db.delete(_db.streaks)..where((t) => t.userId.equals(userId))).go();

    await _db.into(_db.streaks).insert(
          db.StreaksCompanion.insert(
            id: _asString(row['id'], fallback: 'st_$userId'),
            userId: userId,
            currentStreak: Value(_asInt(row['current_streak'], fallback: 0)),
            longestStreak: Value(_asInt(row['longest_streak'], fallback: 0)),
            lastWorkoutDate: Value(_parseDateTime(row['last_workout_date'])),
            updatedAt: Value(_parseDateTime(row['updated_at']) ?? DateTime.now()),
          ),
        );
  }

  Future<void> _upsertLevel(Map<String, dynamic> row, String userId) async {
    await (_db.delete(_db.userLevels)..where((t) => t.userId.equals(userId))).go();

    await _db.into(_db.userLevels).insert(
          db.UserLevelsCompanion.insert(
            id: _asString(row['id'], fallback: 'lv_$userId'),
            userId: userId,
            level: Value(_asInt(row['level'], fallback: 1)),
            xp: Value(_asInt(row['xp'], fallback: 0)),
            title: Value(_asNullableString(row['title'])),
            updatedAt: Value(_parseDateTime(row['updated_at']) ?? DateTime.now()),
          ),
        );
  }

  DateTime? _parseDateTime(Object? value) {
    if (value is! String || value.isEmpty) return null;
    return DateTime.tryParse(value);
  }

  String _asString(Object? value, {String fallback = ''}) {
    if (value == null) return fallback;
    final text = value.toString();
    return text.isEmpty ? fallback : text;
  }

  String? _asNullableString(Object? value) {
    final text = _asString(value);
    return text.isEmpty ? null : text;
  }

  int _asInt(Object? value, {required int fallback}) {
    if (value is int) return value;
    if (value is num) return value.toInt();
    if (value is String) return int.tryParse(value) ?? fallback;
    return fallback;
  }

  int? _asNullableInt(Object? value) {
    if (value == null) return null;
    if (value is int) return value;
    if (value is num) return value.toInt();
    if (value is String) return int.tryParse(value);
    return null;
  }

  double _asDouble(Object? value, {required double fallback}) {
    if (value is double) return value;
    if (value is num) return value.toDouble();
    if (value is String) return double.tryParse(value) ?? fallback;
    return fallback;
  }

  double? _asNullableDouble(Object? value) {
    if (value == null) return null;
    if (value is double) return value;
    if (value is num) return value.toDouble();
    if (value is String) return double.tryParse(value);
    return null;
  }

  bool _asBool(Object? value, {required bool fallback}) {
    if (value is bool) return value;
    if (value is String) {
      final normalized = value.trim().toLowerCase();
      if (normalized == 'true' || normalized == '1') return true;
      if (normalized == 'false' || normalized == '0') return false;
    }
    if (value is num) return value != 0;
    return fallback;
  }

  /// Reacende as conquistas a partir do histórico que acabou de voltar.
  ///
  /// As conquistas não trafegam pelo sync, e não por esquecimento: a API só
  /// aceita `entity: "achievement"` para conquistas cadastradas por uma
  /// academia em `gym_achievements`, com `gym_id` obrigatório. O catálogo do
  /// app é outro — fixo, com ids próprios (`ach_first_step`…) — então toda
  /// conquista enviada volta com `status: "error"`. Testado: volta mesmo.
  ///
  /// Reconciliar os dois catálogos é decisão de produto e mexeria no
  /// isolamento por academia. Enquanto isso não acontece, o que importa para
  /// quem trocou de celular é resolvido aqui: as condições são derivadas de
  /// treinos, sequência e volume, e todos os três voltam no restore. Recalcular
  /// devolve as conquistas sem que elas precisem trafegar.
  ///
  /// O que não volta: a **data** original de desbloqueio, que passa a ser a do
  /// restore, e as famílias que dependem de dado que o app não guarda.
  Future<void> _reconstituirConquistas() async {
    final linha = await (_db.select(_db.workoutSessions)
          ..orderBy([
            (t) => OrderingTerm(expression: t.startedAt, mode: OrderingMode.desc),
          ])
          ..limit(1))
        .getSingleOrNull();
    if (linha == null) return;

    await _gamification.checkAndUnlockAchievements(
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
      ),
    );
  }
}
