/// Exercise library — 80 exercises covering all major muscle groups.
/// These are seeded into the local database on first run.
library;

// ── Muscle Groups ──

class MuscleGroupSeed {

  const MuscleGroupSeed(this.id, this.name, this.colorHex);
  final String id;
  final String name;
  final String colorHex;
}

// ── Exercises ──

class ExerciseSeed {

  const ExerciseSeed(this.id, this.name, this.muscleGroupId);
  final String id;
  final String name;
  final String muscleGroupId;
}

// ── Data ──

class ExerciseLibrary {
  ExerciseLibrary._();

  static const List<MuscleGroupSeed> muscleGroups = [
    MuscleGroupSeed('mg_chest', 'Peito', '#FF6B35'),
    MuscleGroupSeed('mg_back', 'Costas', '#2196F3'),
    MuscleGroupSeed('mg_legs', 'Pernas', '#4CAF50'),
    MuscleGroupSeed('mg_shoulders', 'Ombros', '#9C27B0'),
    MuscleGroupSeed('mg_biceps', 'Bíceps', '#E91E63'),
    MuscleGroupSeed('mg_triceps', 'Tríceps', '#FF9800'),
    MuscleGroupSeed('mg_core', 'Core', '#607D8B'),
    MuscleGroupSeed('mg_cardio', 'Cardio', '#F44336'),
  ];

  static const List<ExerciseSeed> exercises = [
    // ── Chest (10) ──
    ExerciseSeed('ex_bench_barbell', 'Supina Reta com Barra', 'mg_chest'),
    ExerciseSeed('ex_bench_dumbbell', 'Supina Reta com Halteres', 'mg_chest'),
    ExerciseSeed('ex_incline_barbell', 'Supina Inclinada com Barra', 'mg_chest'),
    ExerciseSeed('ex_incline_dumbbell', 'Supina Inclinada com Halteres', 'mg_chest'),
    ExerciseSeed('ex_decline_barbell', 'Supina Declinada com Barra', 'mg_chest'),
    ExerciseSeed('ex_fly_dumbbell', 'Crucifixo com Halteres', 'mg_chest'),
    ExerciseSeed('ex_cable_crossover', 'Crossover', 'mg_chest'),
    ExerciseSeed('ex_pec_deck', 'Peck Deck (Voador)', 'mg_chest'),
    ExerciseSeed('ex_push_up', 'Flexão de Braço', 'mg_chest'),
    ExerciseSeed('ex_chest_press', 'Chest Press Máquina', 'mg_chest'),

    // ── Back (10) ──
    ExerciseSeed('ex_lat_pulldown', 'Puxada Frontal', 'mg_back'),
    ExerciseSeed('ex_close_grip_pulldown', 'Puxada Frontal Fechada', 'mg_back'),
    ExerciseSeed('ex_reverse_pulldown', 'Puxada Supinada', 'mg_back'),
    ExerciseSeed('ex_barbell_row', 'Remada Curvada com Barra', 'mg_back'),
    ExerciseSeed('ex_underhand_row', 'Remada Curvada Supinada', 'mg_back'),
    ExerciseSeed('ex_dumbbell_row', 'Remada Unilateral com Halter', 'mg_back'),
    ExerciseSeed('ex_tbar_row', 'Remada Cavalinho', 'mg_back'),
    ExerciseSeed('ex_seated_row', 'Remada Baixa (Triângulo)', 'mg_back'),
    ExerciseSeed('ex_cable_row', 'Remada Sentada (Polia)', 'mg_back'),
    ExerciseSeed('ex_dumbbell_pullover', 'Pullover com Halter', 'mg_back'),

    // ── Legs (14) ──
    ExerciseSeed('ex_squat_barbell', 'Agachamento Livre', 'mg_legs'),
    ExerciseSeed('ex_front_squat', 'Agachamento Frontal', 'mg_legs'),
    ExerciseSeed('ex_leg_press', 'Leg Press 45°', 'mg_legs'),
    ExerciseSeed('ex_leg_extension', 'Cadeira Extensora', 'mg_legs'),
    ExerciseSeed('ex_leg_curl_lying', 'Mesa Flexora', 'mg_legs'),
    ExerciseSeed('ex_leg_curl_seated', 'Cadeira Flexora', 'mg_legs'),
    ExerciseSeed('ex_stiff', 'Stiff', 'mg_legs'),
    ExerciseSeed('ex_rdl', 'RDL (Romanian Deadlift)', 'mg_legs'),
    ExerciseSeed('ex_lunge', 'Afundo / Passada', 'mg_legs'),
    ExerciseSeed('ex_bulgarian_split', 'Bulgarian Split Squat', 'mg_legs'),
    ExerciseSeed('ex_calf_raise_standing', 'Panturrilha em Pé', 'mg_legs'),
    ExerciseSeed('ex_calf_raise_seated', 'Panturrilha Sentado', 'mg_legs'),
    ExerciseSeed('ex_hack_squat', 'Hack Squat', 'mg_legs'),
    ExerciseSeed('ex_sissy_squat', 'Sissy Squat', 'mg_legs'),

    // ── Shoulders (10) ──
    ExerciseSeed('ex_ohp_barbell', 'Desenvolvimento Militar', 'mg_shoulders'),
    ExerciseSeed('ex_ohp_dumbbell', 'Desenvolvimento com Halteres', 'mg_shoulders'),
    ExerciseSeed('ex_lateral_raise', 'Elevação Lateral', 'mg_shoulders'),
    ExerciseSeed('ex_front_raise', 'Elevação Frontal', 'mg_shoulders'),
    ExerciseSeed('ex_reverse_fly', 'Crucifixo Inverso', 'mg_shoulders'),
    ExerciseSeed('ex_arnold_press', 'Arnold Press', 'mg_shoulders'),
    ExerciseSeed('ex_usher', 'Remada Alta', 'mg_shoulders'),
    ExerciseSeed('ex_face_pull', 'Face Pull', 'mg_shoulders'),
    ExerciseSeed('ex_shoulder_press_machine', 'Desenvolvimento Máquina', 'mg_shoulders'),
    ExerciseSeed('ex_landmine_press', 'Landmine Press', 'mg_shoulders'),

    // ── Biceps (10) ──
    ExerciseSeed('ex_barbell_curl', 'Rosca Direta', 'mg_biceps'),
    ExerciseSeed('ex_dumbbell_curl', 'Rosca Alternada', 'mg_biceps'),
    ExerciseSeed('ex_hammer_curl', 'Rosca Martelo', 'mg_biceps'),
    ExerciseSeed('ex_preacher_curl', 'Rosca Scott', 'mg_biceps'),
    ExerciseSeed('ex_concentration_curl', 'Rosca Concentrada', 'mg_biceps'),
    ExerciseSeed('ex_incline_curl', 'Rosca Inclinada', 'mg_biceps'),
    ExerciseSeed('ex_cable_curl', 'Rosca na Polia', 'mg_biceps'),
    ExerciseSeed('ex_spider_curl', 'Spider Curl', 'mg_biceps'),
    ExerciseSeed('ex_zottman_curl', 'Rosca Zottman', 'mg_biceps'),
    ExerciseSeed('ex_chin_up', 'Barra Fixa Supinada', 'mg_biceps'),

    // ── Triceps (10) ──
    ExerciseSeed('ex_triceps_pushdown', 'Tríceps Pulley', 'mg_triceps'),
    ExerciseSeed('ex_rope_pushdown', 'Tríceps Corda', 'mg_triceps'),
    ExerciseSeed('ex_skull_crusher', 'Tríceps Testa', 'mg_triceps'),
    ExerciseSeed('ex_overhead_extension', 'Tríceps Francês', 'mg_triceps'),
    ExerciseSeed('ex_close_grip_bench', 'Supina Fechada', 'mg_triceps'),
    ExerciseSeed('ex_dips', 'Mergulho / Paralelas', 'mg_triceps'),
    ExerciseSeed('ex_kickback', 'Tríceps Coice', 'mg_triceps'),
    ExerciseSeed('ex_diamond_pushup', 'Flexão Diamante', 'mg_triceps'),
    ExerciseSeed('ex_bench_dips', 'Tríceps Banco', 'mg_triceps'),
    ExerciseSeed('ex_jm_press', 'JM Press', 'mg_triceps'),

    // ── Core (10) ──
    ExerciseSeed('ex_plank', 'Prancha Frontal', 'mg_core'),
    ExerciseSeed('ex_side_plank', 'Prancha Lateral', 'mg_core'),
    ExerciseSeed('ex_crunch', 'Abdominal Crunch', 'mg_core'),
    ExerciseSeed('ex_bicycle_crunch', 'Abdominal Bicicleta', 'mg_core'),
    ExerciseSeed('ex_leg_raise', 'Elevação de Pernas', 'mg_core'),
    ExerciseSeed('ex_cable_crunch', 'Abdominal na Polia', 'mg_core'),
    ExerciseSeed('ex_russian_twist', 'Russian Twist', 'mg_core'),
    ExerciseSeed('ex_dead_bug', 'Dead Bug', 'mg_core'),
    ExerciseSeed('ex_bird_dog', 'Bird Dog', 'mg_core'),
    ExerciseSeed('ex_pallof_press', 'Pallof Press', 'mg_core'),

    // ── Cardio (6) ──
    ExerciseSeed('ex_running', 'Corrida', 'mg_cardio'),
    ExerciseSeed('ex_cycling', 'Ciclismo', 'mg_cardio'),
    ExerciseSeed('ex_rowing_machine', 'Remo Indoor', 'mg_cardio'),
    ExerciseSeed('ex_elliptical', 'Elíptico', 'mg_cardio'),
    ExerciseSeed('ex_jump_rope', 'Pular Corda', 'mg_cardio'),
    ExerciseSeed('ex_hiit', 'HIIT', 'mg_cardio'),
  ];

  static const int totalExercises = 80;
}
