import 'dart:io';

import 'package:drift/drift.dart';
import 'package:drift/native.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

import '../../core/utils/exercise_icon_tokens.dart';

part 'app_database.g.dart';

// ── Tables ──

class MuscleGroups extends Table {
  TextColumn get id => text()();
  TextColumn get name => text()();
  TextColumn get colorHex => text().withDefault(const Constant('#FFFFFF'))();

  @override
  Set<Column> get primaryKey => {id};
}

class Exercises extends Table {
  TextColumn get id => text()();
  TextColumn get name => text()();
  TextColumn get muscleGroupId => text().nullable()();
  TextColumn get modality => text().withDefault(const Constant('strength'))();
  TextColumn get trackingType =>
      text().withDefault(const Constant('strength'))();
  TextColumn get imageAsset => text().nullable()();
  BoolColumn get isCustom => boolean().withDefault(const Constant(false))();
  TextColumn get userId => text().nullable()();
  DateTimeColumn get createdAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};
}

class WorkoutTemplates extends Table {
  TextColumn get id => text()();
  TextColumn get userId => text()();
  TextColumn get name => text()();
  TextColumn get description => text().nullable()();
  IntColumn get exerciseCount => integer().withDefault(const Constant(0))();
  DateTimeColumn get createdAt => dateTime().withDefault(currentDateAndTime)();
  DateTimeColumn get updatedAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};
}

class WorkoutTemplateExercises extends Table {
  TextColumn get id => text()();
  TextColumn get templateId => text()();
  TextColumn get exerciseId => text()();
  IntColumn get orderIndex => integer()();
  RealColumn get defaultWeightKg => real().nullable()();
  IntColumn get defaultReps => integer().nullable()();
  IntColumn get defaultSets => integer().nullable()();

  @override
  Set<Column> get primaryKey => {id};
}

class WorkoutSessions extends Table {
  TextColumn get id => text()();
  TextColumn get userId => text()();
  TextColumn get templateId => text().nullable()();
  TextColumn get name => text()();
  DateTimeColumn get startedAt => dateTime()();
  DateTimeColumn get finishedAt => dateTime().nullable()();
  IntColumn get durationMinutes => integer().nullable()();
  RealColumn get totalVolumeKg => real().withDefault(const Constant(0.0))();
  TextColumn get notes => text().nullable()();
  BoolColumn get isSynced => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {id};
}

class WorkoutSessionExercises extends Table {
  TextColumn get id => text()();
  TextColumn get sessionId => text()();
  TextColumn get exerciseId => text()();
  RealColumn get weightKg => real().nullable()();
  IntColumn get reps => integer().nullable()();
  IntColumn get sets => integer().nullable()();
  IntColumn get orderIndex => integer()();
  TextColumn get notes => text().nullable()();
  BoolColumn get isCompleted => boolean().withDefault(const Constant(true))();

  @override
  Set<Column> get primaryKey => {id};
}

class Streaks extends Table {
  TextColumn get id => text()();
  TextColumn get userId => text()();
  IntColumn get currentStreak => integer().withDefault(const Constant(0))();
  IntColumn get longestStreak => integer().withDefault(const Constant(0))();
  DateTimeColumn get lastWorkoutDate => dateTime().nullable()();
  DateTimeColumn get updatedAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};

  @override
  List<String> get customConstraints => ['UNIQUE(user_id)'];
}

class UserLevels extends Table {
  TextColumn get id => text()();
  TextColumn get userId => text()();
  IntColumn get level => integer().withDefault(const Constant(1))();
  IntColumn get xp => integer().withDefault(const Constant(0))();
  TextColumn get title => text().nullable()();
  DateTimeColumn get updatedAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};

  @override
  List<String> get customConstraints => ['UNIQUE(user_id)'];
}

class Achievements extends Table {
  TextColumn get id => text()();
  TextColumn get code => text()();
  TextColumn get name => text()();
  TextColumn get description => text()();
  TextColumn get iconCode => text().withDefault(const Constant('trophy'))();
  DateTimeColumn get createdAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};
}

class UserAchievements extends Table {
  TextColumn get id => text()();
  TextColumn get userId => text()();
  TextColumn get achievementId => text()();
  DateTimeColumn get unlockedAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};
}

class UserProfile extends Table {
  TextColumn get id => text()();
  TextColumn get name => text()();
  TextColumn get email => text().nullable()();
  TextColumn get avatarUrl => text().nullable()();
  IntColumn get weeklyGoal => integer().withDefault(const Constant(4))();
  IntColumn get yearlyGoal => integer().withDefault(const Constant(0))();
  RealColumn get bodyWeightKg => real().nullable()();
  TextColumn get unitSystem => text().withDefault(const Constant('kg'))();
  BoolColumn get isPremium => boolean().withDefault(const Constant(false))();
  BoolColumn get hasAcceptedDisclaimer =>
      boolean().withDefault(const Constant(false))();
  BoolColumn get hasSeenOnboarding =>
      boolean().withDefault(const Constant(false))();
  DateTimeColumn get createdAt => dateTime().withDefault(currentDateAndTime)();
  DateTimeColumn get updatedAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};
}

class HealthDailyMetrics extends Table {
  TextColumn get id => text()();
  TextColumn get userId => text().nullable()();
  DateTimeColumn get dateDay => dateTime()();
  IntColumn get steps => integer().withDefault(const Constant(0))();
  RealColumn get activeEnergyKcal => real().withDefault(const Constant(0.0))();
  TextColumn get source => text().withDefault(const Constant('unknown'))();
  DateTimeColumn get syncedAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};
}

// ── Database ──

@DriftDatabase(
  tables: [
    UserProfile,
    MuscleGroups,
    Exercises,
    WorkoutTemplates,
    WorkoutTemplateExercises,
    WorkoutSessions,
    WorkoutSessionExercises,
    Streaks,
    UserLevels,
    Achievements,
    UserAchievements,
    HealthDailyMetrics,
  ],
)
class AppDatabase extends _$AppDatabase {
  AppDatabase() : super(_openConnection());

  AppDatabase.connect(DatabaseConnection super.connection);

  @override
  int get schemaVersion => 4;

  @override
  MigrationStrategy get migration => MigrationStrategy(
        onCreate: (Migrator m) async {
          await m.createAll();

          // Indexes
          await m.createIndex(Index(
            'idx_sessions_user_date',
            'CREATE INDEX IF NOT EXISTS idx_sessions_user_date '
                'ON workout_sessions (user_id, started_at)',
          ));

          await m.createIndex(Index(
            'idx_session_exercises_session',
            'CREATE INDEX IF NOT EXISTS idx_session_exercises_session '
                'ON workout_session_exercises (session_id)',
          ));

          await m.createIndex(Index(
            'idx_template_exercises_template',
            'CREATE INDEX IF NOT EXISTS idx_template_exercises_template '
                'ON workout_template_exercises (template_id)',
          ));

          await m.createIndex(Index(
            'idx_exercises_muscle_group',
            'CREATE INDEX IF NOT EXISTS idx_exercises_muscle_group '
                'ON exercises (muscle_group_id)',
          ));

          await m.createIndex(Index(
            'idx_exercises_modality',
            'CREATE INDEX IF NOT EXISTS idx_exercises_modality '
                'ON exercises (modality)',
          ));

          await m.createIndex(Index(
            'idx_health_daily_metrics_date',
            'CREATE INDEX IF NOT EXISTS idx_health_daily_metrics_date '
                'ON health_daily_metrics (date_day)',
          ));

          // Seed data
          await seedMuscleGroups();
          await seedAchievements();
        },
        onUpgrade: (Migrator m, int from, int to) async {
          if (from < 2) {
            await m.createTable(healthDailyMetrics);
            await m.createIndex(Index(
              'idx_health_daily_metrics_date',
              'CREATE INDEX IF NOT EXISTS idx_health_daily_metrics_date '
                  'ON health_daily_metrics (date_day)',
            ));
          }
          if (from < 3) {
            await m.addColumn(exercises, exercises.modality);
            await m.addColumn(exercises, exercises.trackingType);
            await m.addColumn(exercises, exercises.imageAsset);
            await m.createIndex(Index(
              'idx_exercises_modality',
              'CREATE INDEX IF NOT EXISTS idx_exercises_modality '
                  'ON exercises (modality)',
            ));

            await customStatement(
              "UPDATE exercises SET modality = 'cardio', tracking_type = "
              "'distance' WHERE id IN ('ex_running','ex_cycling',"
              "'ex_rowing_machine','ex_elliptical')",
            );
            await customStatement(
              "UPDATE exercises SET modality = 'cardio', tracking_type = "
              "'time' WHERE id = 'ex_jump_rope'",
            );
            await customStatement(
              "UPDATE exercises SET modality = 'hiit', tracking_type = "
              "'interval' WHERE id = 'ex_hiit'",
            );
            await customStatement(
              "UPDATE exercises SET modality = 'mobility', tracking_type = "
              "'time' WHERE id IN ('ex_dynamic_stretch','ex_cat_cow',"
              "'ex_thoracic_rotation')",
            );
            await customStatement(
              "UPDATE exercises SET modality = 'mobility', tracking_type = "
              "'session' WHERE id IN ('ex_hip_mobility_flow',"
              "'ex_worlds_greatest_stretch')",
            );
            await customStatement(
              'UPDATE exercises SET image_asset = CASE WHEN modality = '
              "'cardio' THEN 'ms:monitor_heart' "
              "WHEN modality = 'hiit' THEN 'ms:sprint' "
              "WHEN modality = 'mobility' THEN 'ms:self_improvement' "
              "WHEN modality = 'functional' THEN 'ms:sports_gymnastics' "
              "WHEN modality = 'recovery' THEN 'ms:healing' "
              "ELSE 'ms:fitness_center' END "
              "WHERE image_asset IS NULL OR image_asset = '' OR image_asset "
              "LIKE 'assets/exercises/%'",
            );
          }
          if (from < 4) {
            await m.addColumn(userProfile, userProfile.yearlyGoal);
            await m.addColumn(userProfile, userProfile.bodyWeightKg);
          }
        },
      );

  /// Seed default muscle groups.
  Future<void> seedMuscleGroups() async {
    final count = await countMuscleGroupEntries();
    if (count == 0) {
      await batch((b) {
        for (final mg in _muscleGroupData) {
          b.insert(
              muscleGroups,
              MuscleGroupsCompanion.insert(
                id: mg.id,
                name: mg.name,
                colorHex: Value(mg.colorHex),
              ));
        }
      });
    }
  }

  /// Apaga tudo o que pertence a uma pessoa, preservando os catálogos.
  ///
  /// Existe por causa da troca de conta no mesmo aparelho. O logout limpa a
  /// sessão e não tocava no banco: quem entrasse depois via o histórico, a
  /// sequência, o nível e as conquistas de quem saiu. Com o envio para a nuvem
  /// ligado, ficou pior que exibição indevida — os treinos da pessoa anterior
  /// subiam para a conta de quem entrou.
  ///
  /// Grupos musculares, exercícios e o catálogo de conquistas ficam: são dados
  /// de referência, iguais para todo mundo, e apagá-los só forçaria um novo
  /// seed.
  Future<void> limparDadosDoUsuario() async {
    await transaction(() async {
      await delete(workoutSessionExercises).go();
      await delete(workoutSessions).go();
      await delete(workoutTemplateExercises).go();
      await delete(workoutTemplates).go();
      await delete(userAchievements).go();
      await delete(streaks).go();
      await delete(userLevels).go();
      await delete(userProfile).go();
      await delete(healthDailyMetrics).go();
    });
  }

  /// Seed default achievements, inserting only missing codes.
  Future<void> seedAchievements() async {
    final existing = await (select(achievements)).get();
    final existingCodes = existing.map((row) => row.code).toSet();
    final missing = _achievementData
        .where((achievement) => !existingCodes.contains(achievement.code))
        .toList();

    if (missing.isNotEmpty) {
      await batch((b) {
        for (final a in missing) {
          b.insert(
            achievements,
            AchievementsCompanion.insert(
              id: a.id,
              code: a.code,
              name: a.name,
              description: a.description,
              iconCode: Value(a.iconCode),
              createdAt: Value(DateTime.now()),
            ),
          );
        }
      });
    }
  }

  Future<int> countAchievementEntries() async {
    final countExp = achievements.id.count();
    final row =
        await (selectOnly(achievements)..addColumns([countExp])).getSingle();
    return row.read(countExp) ?? 0;
  }

  /// Seed default exercises (call manually after DB init).
  Future<void> seedExercises() async {
    final existingIds =
        (await (select(exercises)).get()).map((row) => row.id).toSet();
    final missing = _exerciseData
        .where((exercise) => !existingIds.contains(exercise.id))
        .toList();

    if (missing.isNotEmpty) {
      await batch((b) {
        for (final ex in missing) {
          b.insert(
              exercises,
              ExercisesCompanion.insert(
                id: ex.id,
                name: ex.name,
                muscleGroupId: Value(ex.muscleGroupId),
                modality: Value(ex.modality),
                trackingType: Value(ex.trackingType),
                imageAsset: Value(
                  ex.imageAsset ?? _defaultImageForExercise(ex.id, ex.modality),
                ),
                isCustom: const Value(false),
                createdAt: Value(DateTime.now()),
              ));
        }
      });
    }

    await customStatement(
      'UPDATE exercises SET image_asset = CASE WHEN modality = '
      "'cardio' THEN 'ms:monitor_heart' "
      "WHEN modality = 'hiit' THEN 'ms:sprint' "
      "WHEN modality = 'mobility' THEN 'ms:self_improvement' "
      "WHEN modality = 'functional' THEN 'ms:sports_gymnastics' "
      "WHEN modality = 'recovery' THEN 'ms:healing' "
      "ELSE 'ms:fitness_center' END "
      "WHERE id LIKE 'ex_%' AND id NOT LIKE 'ex_custom_%'",
    );
  }

  Future<int> countMuscleGroupEntries() async {
    final countExp = muscleGroups.id.count();
    final row =
        await (selectOnly(muscleGroups)..addColumns([countExp])).getSingle();
    return row.read(countExp) ?? 0;
  }

  Future<int> countExerciseEntries() async {
    final countExp = exercises.id.count();
    final row =
        await (selectOnly(exercises)..addColumns([countExp])).getSingle();
    return row.read(countExp) ?? 0;
  }

  Future<int> countSessionEntries() async {
    final countExp = workoutSessions.id.count();
    final row =
        await (selectOnly(workoutSessions)..addColumns([countExp])).getSingle();
    return row.read(countExp) ?? 0;
  }

  Future<double> getTotalVolumeAllTime() async {
    final rows = await (select(workoutSessions)).get();
    return rows.fold<double>(0, (sum, r) => sum + r.totalVolumeKg);
  }

  String _defaultImageForModality(String modality) {
    return exerciseIconTokenForModality(modality);
  }

  String _defaultImageForExercise(String exerciseId, String modality) {
    if (exerciseId.startsWith('ex_') && !exerciseId.startsWith('ex_custom_')) {
      return exerciseIconTokenForExercise(
        exerciseId: exerciseId,
        modality: modality,
      );
    }
    return _defaultImageForModality(modality);
  }

  DateTime _dayOnly(DateTime date) => DateTime(date.year, date.month, date.day);

  Future<void> upsertHealthDailyMetric({
    required DateTime date,
    required int steps,
    required double activeEnergyKcal,
    required String source,
    String? userId,
  }) async {
    final day = _dayOnly(date);
    final id = '${userId ?? 'local'}_${day.toIso8601String().split('T').first}';

    await into(healthDailyMetrics).insertOnConflictUpdate(
      HealthDailyMetricsCompanion(
        id: Value(id),
        userId: Value(userId),
        dateDay: Value(day),
        steps: Value(steps),
        activeEnergyKcal: Value(activeEnergyKcal),
        source: Value(source),
        syncedAt: Value(DateTime.now()),
      ),
    );
  }

  Future<HealthDailyMetric?> getHealthDailyMetric({
    required DateTime date,
    String? userId,
  }) async {
    final day = _dayOnly(date);
    final query = select(healthDailyMetrics)
      ..where((t) => t.dateDay.equals(day))
      ..orderBy([(t) => OrderingTerm.desc(t.syncedAt)]);

    // Sem usuário, a consulta precisa pedir as linhas SEM usuário — não
    // "qualquer uma". `HealthSyncScreen._currentUserId()` devolve null quando
    // não há sessão, e antes disso a tela deslogada recebia os passos de quem
    // estava logado. Com duas contas no aparelho eram duas linhas no mesmo
    // dia, e o `getSingleOrNull` abaixo estourava.
    if (userId != null && userId.isNotEmpty) {
      query.where((t) => t.userId.equals(userId));
    } else {
      query.where((t) => t.userId.isNull());
    }
    return query.getSingleOrNull();
  }

  Future<List<HealthDailyMetric>> getRecentHealthDailyMetrics({
    int limit = 7,
    String? userId,
  }) async {
    final query = select(healthDailyMetrics)
      ..orderBy([(t) => OrderingTerm.desc(t.dateDay)])
      ..limit(limit);
    // Mesma regra da leitura do dia: sem usuário, só as linhas sem usuário.
    if (userId != null && userId.isNotEmpty) {
      query.where((t) => t.userId.equals(userId));
    } else {
      query.where((t) => t.userId.isNull());
    }
    return query.get();
  }

  // ── Seed data ──

  static const _muscleGroupData = [
    _SeedMG('mg_chest', 'Peito', '#FF6B35'),
    _SeedMG('mg_back', 'Costas', '#2196F3'),
    _SeedMG('mg_legs', 'Pernas', '#4CAF50'),
    _SeedMG('mg_shoulders', 'Ombros', '#9C27B0'),
    _SeedMG('mg_biceps', 'Bíceps', '#E91E63'),
    _SeedMG('mg_triceps', 'Tríceps', '#FF9800'),
    _SeedMG('mg_core', 'Core', '#607D8B'),
    _SeedMG('mg_cardio', 'Cardio', '#F44336'),
  ];

  static const _exerciseData = [
    // Chest
    _SeedEx('ex_bench_barbell', 'Supina Reta com Barra', 'mg_chest'),
    _SeedEx('ex_bench_dumbbell', 'Supina Reta com Halteres', 'mg_chest'),
    _SeedEx('ex_incline_barbell', 'Supina Inclinada com Barra', 'mg_chest'),
    _SeedEx('ex_incline_dumbbell', 'Supina Inclinada com Halteres', 'mg_chest'),
    _SeedEx('ex_decline_barbell', 'Supina Declinada com Barra', 'mg_chest'),
    _SeedEx('ex_fly_dumbbell', 'Crucifixo com Halteres', 'mg_chest'),
    _SeedEx('ex_cable_crossover', 'Crossover', 'mg_chest'),
    _SeedEx('ex_pec_deck', 'Peck Deck (Voador)', 'mg_chest'),
    _SeedEx('ex_push_up', 'Flexão de Braço', 'mg_chest'),
    _SeedEx('ex_chest_press', 'Chest Press Máquina', 'mg_chest'),
    // Back
    _SeedEx('ex_lat_pulldown', 'Puxada Frontal', 'mg_back'),
    _SeedEx('ex_close_grip_pulldown', 'Puxada Frontal Fechada', 'mg_back'),
    _SeedEx('ex_reverse_pulldown', 'Puxada Supinada', 'mg_back'),
    _SeedEx('ex_barbell_row', 'Remada Curvada com Barra', 'mg_back'),
    _SeedEx('ex_underhand_row', 'Remada Curvada Supinada', 'mg_back'),
    _SeedEx('ex_dumbbell_row', 'Remada Unilateral com Halter', 'mg_back'),
    _SeedEx('ex_tbar_row', 'Remada Cavalinho', 'mg_back'),
    _SeedEx('ex_seated_row', 'Remada Baixa (Triângulo)', 'mg_back'),
    _SeedEx('ex_cable_row', 'Remada Sentada (Polia)', 'mg_back'),
    _SeedEx('ex_dumbbell_pullover', 'Pullover com Halter', 'mg_back'),
    // Legs
    _SeedEx('ex_squat_barbell', 'Agachamento Livre', 'mg_legs'),
    _SeedEx('ex_front_squat', 'Agachamento Frontal', 'mg_legs'),
    _SeedEx('ex_leg_press', 'Leg Press 45°', 'mg_legs'),
    _SeedEx('ex_leg_extension', 'Cadeira Extensora', 'mg_legs'),
    _SeedEx('ex_leg_curl_lying', 'Mesa Flexora', 'mg_legs'),
    _SeedEx('ex_leg_curl_seated', 'Cadeira Flexora', 'mg_legs'),
    _SeedEx('ex_stiff', 'Stiff', 'mg_legs'),
    _SeedEx('ex_rdl', 'RDL (Romanian Deadlift)', 'mg_legs'),
    _SeedEx('ex_lunge', 'Afundo / Passada', 'mg_legs'),
    _SeedEx('ex_bulgarian_split', 'Bulgarian Split Squat', 'mg_legs'),
    _SeedEx('ex_calf_raise_standing', 'Panturrilha em Pé', 'mg_legs'),
    _SeedEx('ex_calf_raise_seated', 'Panturrilha Sentado', 'mg_legs'),
    _SeedEx('ex_hack_squat', 'Hack Squat', 'mg_legs'),
    _SeedEx('ex_sissy_squat', 'Sissy Squat', 'mg_legs'),
    // Shoulders
    _SeedEx('ex_ohp_barbell', 'Desenvolvimento Militar', 'mg_shoulders'),
    _SeedEx('ex_ohp_dumbbell', 'Desenvolvimento com Halteres', 'mg_shoulders'),
    _SeedEx('ex_lateral_raise', 'Elevação Lateral', 'mg_shoulders'),
    _SeedEx('ex_front_raise', 'Elevação Frontal', 'mg_shoulders'),
    _SeedEx('ex_reverse_fly', 'Crucifixo Inverso', 'mg_shoulders'),
    _SeedEx('ex_arnold_press', 'Arnold Press', 'mg_shoulders'),
    _SeedEx('ex_usher', 'Remada Alta', 'mg_shoulders'),
    _SeedEx('ex_face_pull', 'Face Pull', 'mg_shoulders'),
    _SeedEx(
        'ex_shoulder_press_machine', 'Desenvolvimento Máquina', 'mg_shoulders'),
    _SeedEx('ex_landmine_press', 'Landmine Press', 'mg_shoulders'),
    // Biceps
    _SeedEx('ex_barbell_curl', 'Rosca Direta', 'mg_biceps'),
    _SeedEx('ex_dumbbell_curl', 'Rosca Alternada', 'mg_biceps'),
    _SeedEx('ex_hammer_curl', 'Rosca Martelo', 'mg_biceps'),
    _SeedEx('ex_preacher_curl', 'Rosca Scott', 'mg_biceps'),
    _SeedEx('ex_concentration_curl', 'Rosca Concentrada', 'mg_biceps'),
    _SeedEx('ex_incline_curl', 'Rosca Inclinada', 'mg_biceps'),
    _SeedEx('ex_cable_curl', 'Rosca na Polia', 'mg_biceps'),
    _SeedEx('ex_spider_curl', 'Spider Curl', 'mg_biceps'),
    _SeedEx('ex_zottman_curl', 'Rosca Zottman', 'mg_biceps'),
    _SeedEx('ex_chin_up', 'Barra Fixa Supinada', 'mg_biceps'),
    // Triceps
    _SeedEx('ex_triceps_pushdown', 'Tríceps Pulley', 'mg_triceps'),
    _SeedEx('ex_rope_pushdown', 'Tríceps Corda', 'mg_triceps'),
    _SeedEx('ex_skull_crusher', 'Tríceps Testa', 'mg_triceps'),
    _SeedEx('ex_overhead_extension', 'Tríceps Francês', 'mg_triceps'),
    _SeedEx('ex_close_grip_bench', 'Supina Fechada', 'mg_triceps'),
    _SeedEx('ex_dips', 'Mergulho / Paralelas', 'mg_triceps'),
    _SeedEx('ex_kickback', 'Tríceps Coice', 'mg_triceps'),
    _SeedEx('ex_diamond_pushup', 'Flexão Diamante', 'mg_triceps'),
    _SeedEx('ex_bench_dips', 'Tríceps Banco', 'mg_triceps'),
    _SeedEx('ex_jm_press', 'JM Press', 'mg_triceps'),
    // Core
    _SeedEx('ex_plank', 'Prancha Frontal', 'mg_core'),
    _SeedEx('ex_side_plank', 'Prancha Lateral', 'mg_core'),
    _SeedEx('ex_crunch', 'Abdominal Crunch', 'mg_core'),
    _SeedEx('ex_bicycle_crunch', 'Abdominal Bicicleta', 'mg_core'),
    _SeedEx('ex_leg_raise', 'Elevação de Pernas', 'mg_core'),
    _SeedEx('ex_cable_crunch', 'Abdominal na Polia', 'mg_core'),
    _SeedEx('ex_russian_twist', 'Russian Twist', 'mg_core'),
    _SeedEx('ex_dead_bug', 'Dead Bug', 'mg_core'),
    _SeedEx('ex_bird_dog', 'Bird Dog', 'mg_core'),
    _SeedEx('ex_pallof_press', 'Pallof Press', 'mg_core'),
    // Cardio
    _SeedEx('ex_running', 'Corrida', 'mg_cardio',
        modality: 'cardio',
        trackingType: 'distance',
        imageAsset: 'ms:monitor_heart'),
    _SeedEx('ex_cycling', 'Ciclismo', 'mg_cardio',
        modality: 'cardio',
        trackingType: 'distance',
        imageAsset: 'ms:monitor_heart'),
    _SeedEx('ex_rowing_machine', 'Remo Indoor', 'mg_cardio',
        modality: 'cardio',
        trackingType: 'distance',
        imageAsset: 'ms:monitor_heart'),
    _SeedEx('ex_elliptical', 'Elíptico', 'mg_cardio',
        modality: 'cardio',
        trackingType: 'distance',
        imageAsset: 'ms:monitor_heart'),
    _SeedEx('ex_jump_rope', 'Pular Corda', 'mg_cardio',
        modality: 'cardio',
        trackingType: 'time',
        imageAsset: 'ms:monitor_heart'),
    _SeedEx('ex_hiit', 'HIIT', 'mg_cardio',
        modality: 'hiit', trackingType: 'interval', imageAsset: 'ms:sprint'),
    // Mobility
    _SeedEx('ex_dynamic_stretch', 'Alongamento Dinâmico', 'mg_core',
        modality: 'mobility',
        trackingType: 'time',
        imageAsset: 'ms:self_improvement'),
    _SeedEx('ex_cat_cow', 'Cat-Cow', 'mg_core',
        modality: 'mobility',
        trackingType: 'time',
        imageAsset: 'ms:self_improvement'),
    _SeedEx('ex_thoracic_rotation', 'Rotação Torácica', 'mg_core',
        modality: 'mobility',
        trackingType: 'time',
        imageAsset: 'ms:self_improvement'),
    _SeedEx('ex_hip_mobility_flow', 'Fluxo de Mobilidade de Quadril', 'mg_core',
        modality: 'mobility',
        trackingType: 'session',
        imageAsset: 'ms:self_improvement'),
    _SeedEx('ex_worlds_greatest_stretch', "World's Greatest Stretch", 'mg_core',
        modality: 'mobility',
        trackingType: 'session',
        imageAsset: 'ms:self_improvement'),
  ];

  // ── 30 Achievements (Phase 2 expanded) ──
  static const _achievementData = [
    _SeedAch('ach_first_step', 'first_step', 'Primeiro Passo',
        'Complete seu primeiro treino', 'fitness_center'),
    _SeedAch('ach_perfect_week', 'perfect_week', 'Semana Perfeita',
        'Mantenha uma sequência de 7 dias', 'local_fire_department'),
    _SeedAch(
        'ach_marathon_streak',
        'marathon_streak',
        'Maratona de Consistência',
        'Mantenha uma sequência de 30 dias',
        'whatshot'),
    _SeedAch('ach_unstoppable', 'unstoppable', 'Imparável',
        'Mantenha uma sequência de 90 dias', 'bolt'),
    _SeedAch('ach_legend', 'legend', 'Lenda',
        'Mantenha uma sequência de 365 dias', 'stars'),
    _SeedAch('ach_half_ton', 'half_ton', 'Meia Tonelada',
        'Levante 500kg em um único treino', 'fitness_center'),
    _SeedAch('ach_century', 'century', 'Centenário', 'Complete 100 treinos',
        'military_tech'),
    _SeedAch('ach_one_ton', 'one_ton', 'Uma Tonelada',
        'Levante 1000kg em um único treino', 'scale'),
    _SeedAch('ach_two_tons', 'two_tons', 'Duas Toneladas',
        'Levante 2000kg em um único treino', 'scale'),
    _SeedAch('ach_truck', 'truck', 'Caminhão',
        'Levante 5000kg em um único treino', 'local_shipping'),
    _SeedAch('ach_mountain', 'mountain', 'Montanha',
        'Acumule 10000kg de volume total', 'terrain'),
    _SeedAch('ach_iron_supina', 'iron_supina', 'Supina de Ferro',
        'Faça supina com 100kg', 'emoji_events'),
    _SeedAch('ach_titan_squat', 'titan_squat', 'Agachamento Titã',
        'Agache com 120kg', 'sports_gymnastics'),
    _SeedAch('ach_diamond_deadlift', 'diamond_deadlift',
        'Levantamento Diamante', 'Faça terra com 150kg', 'diamond'),
    _SeedAch('ach_pr_hunter', 'pr_hunter', 'Caçador de PR',
        'Bata 10 recordes pessoais', 'flag'),
    _SeedAch('ach_pr_master', 'pr_master', 'Mestre dos PRs',
        'Bata 50 recordes pessoais', 'workspace_premium'),
    _SeedAch('ach_warrior', 'warrior', 'Guerreiro', 'Complete 500 treinos',
        'military_tech'),
    _SeedAch('ach_immortal', 'immortal', 'Imortal', 'Complete 1000 treinos',
        'shield'),
    _SeedAch('ach_consistent', 'consistent', 'Consistente',
        'Treine 4x por semana durante 1 mês', 'calendar_month'),
    _SeedAch('ach_machine', 'machine', 'Máquina',
        'Complete 30 treinos em um mês', 'precision_manufacturing'),
    _SeedAch('ach_early_bird', 'early_bird', 'Madrugador',
        'Treine antes das 7h da manhã', 'wb_sunny'),
    _SeedAch('ach_night_owl', 'night_owl', 'Coruja da Noite',
        'Treine depois das 21h', 'nights_stay'),
    _SeedAch('ach_holiday_hero', 'holiday_hero', 'Herói do Feriado',
        'Treine em um feriado', 'celebration'),
    _SeedAch('ach_new_year_new_me', 'new_year_new_me', 'Ano Novo, Novo Eu',
        'Complete seu primeiro treino do ano', 'event'),
    _SeedAch('ach_marathon', 'marathon', 'Maratonista',
        'Treine por 90+ minutos', 'timer'),
    _SeedAch('ach_quickie', 'quickie', 'Relâmpago',
        'Finalize um treino em menos de 15 minutos', 'flash_on'),
    _SeedAch('ach_variety_seeker', 'variety_seeker', 'Explorador de Exercícios',
        'Experimente 20 exercícios diferentes', 'explore'),
    _SeedAch('ach_loyalist', 'loyalist', 'Leal ao Ferro',
        'Use o app por 6 meses', 'favorite'),
    _SeedAch('ach_ambassador', 'ambassador', 'Embaixador',
        'Compartilhe 10 treinos', 'share'),
    _SeedAch('ach_weekend_warrior', 'weekend_warrior',
        'Guerreiro de Fim de Semana', 'Treine no sábado e domingo', 'weekend'),
  ];
}

class _SeedMG {
  const _SeedMG(this.id, this.name, this.colorHex);
  final String id;
  final String name;
  final String colorHex;
}

class _SeedEx {

  const _SeedEx(
    this.id,
    this.name,
    this.muscleGroupId, {
    this.modality = 'strength',
    this.trackingType = 'strength',
    this.imageAsset,
  });
  final String id;
  final String name;
  final String muscleGroupId;
  final String modality;
  final String trackingType;
  final String? imageAsset;
}

class _SeedAch {
  const _SeedAch(
      this.id, this.code, this.name, this.description, this.iconCode);
  final String id;
  final String code;
  final String name;
  final String description;
  final String iconCode;
}

// ── Database Connection ──

LazyDatabase _openConnection() {
  return LazyDatabase(() async {
    final dbFolder = await getApplicationDocumentsDirectory();
    final file = File(p.join(dbFolder.path, 'ironlog.sqlite'));
    return NativeDatabase(file);
  });
}
