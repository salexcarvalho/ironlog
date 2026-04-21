"""IronLog API — Exercise library seed data."""

MUSCLE_GROUPS = [
    ("mg_chest", "Peito", "#FF6B35"),
    ("mg_back", "Costas", "#2196F3"),
    ("mg_legs", "Pernas", "#4CAF50"),
    ("mg_shoulders", "Ombros", "#9C27B0"),
    ("mg_biceps", "Bíceps", "#E91E63"),
    ("mg_triceps", "Tríceps", "#FF9800"),
    ("mg_core", "Core", "#607D8B"),
    ("mg_cardio", "Cardio", "#F44336"),
]

EXERCISES = [
    # Chest
    ("ex_bench_barbell", "Supina Reta com Barra", "mg_chest"),
    ("ex_bench_dumbbell", "Supina Reta com Halteres", "mg_chest"),
    ("ex_incline_barbell", "Supina Inclinada com Barra", "mg_chest"),
    ("ex_incline_dumbbell", "Supina Inclinada com Halteres", "mg_chest"),
    ("ex_decline_barbell", "Supina Declinada com Barra", "mg_chest"),
    ("ex_fly_dumbbell", "Crucifixo com Halteres", "mg_chest"),
    ("ex_cable_crossover", "Crossover", "mg_chest"),
    ("ex_pec_deck", "Peck Deck (Voador)", "mg_chest"),
    ("ex_push_up", "Flexão de Braço", "mg_chest"),
    ("ex_chest_press", "Chest Press Máquina", "mg_chest"),
    # Back
    ("ex_lat_pulldown", "Puxada Frontal", "mg_back"),
    ("ex_close_grip_pulldown", "Puxada Frontal Fechada", "mg_back"),
    ("ex_reverse_pulldown", "Puxada Supinada", "mg_back"),
    ("ex_barbell_row", "Remada Curvada com Barra", "mg_back"),
    ("ex_underhand_row", "Remada Curvada Supinada", "mg_back"),
    ("ex_dumbbell_row", "Remada Unilateral com Halter", "mg_back"),
    ("ex_tbar_row", "Remada Cavalinho", "mg_back"),
    ("ex_seated_row", "Remada Baixa (Triângulo)", "mg_back"),
    ("ex_cable_row", "Remada Sentada (Polia)", "mg_back"),
    ("ex_dumbbell_pullover", "Pullover com Halter", "mg_back"),
    # Legs
    ("ex_squat_barbell", "Agachamento Livre", "mg_legs"),
    ("ex_front_squat", "Agachamento Frontal", "mg_legs"),
    ("ex_leg_press", "Leg Press 45°", "mg_legs"),
    ("ex_leg_extension", "Cadeira Extensora", "mg_legs"),
    ("ex_leg_curl_lying", "Mesa Flexora", "mg_legs"),
    ("ex_leg_curl_seated", "Cadeira Flexora", "mg_legs"),
    ("ex_stiff", "Stiff", "mg_legs"),
    ("ex_rdl", "RDL (Romanian Deadlift)", "mg_legs"),
    ("ex_lunge", "Afundo / Passada", "mg_legs"),
    ("ex_bulgarian_split", "Bulgarian Split Squat", "mg_legs"),
    ("ex_calf_raise_standing", "Panturrilha em Pé", "mg_legs"),
    ("ex_calf_raise_seated", "Panturrilha Sentado", "mg_legs"),
    ("ex_hack_squat", "Hack Squat", "mg_legs"),
    ("ex_sissy_squat", "Sissy Squat", "mg_legs"),
    # Shoulders
    ("ex_ohp_barbell", "Desenvolvimento Militar", "mg_shoulders"),
    ("ex_ohp_dumbbell", "Desenvolvimento com Halteres", "mg_shoulders"),
    ("ex_lateral_raise", "Elevação Lateral", "mg_shoulders"),
    ("ex_front_raise", "Elevação Frontal", "mg_shoulders"),
    ("ex_reverse_fly", "Crucifixo Inverso", "mg_shoulders"),
    ("ex_arnold_press", "Arnold Press", "mg_shoulders"),
    ("ex_usher", "Remada Alta", "mg_shoulders"),
    ("ex_face_pull", "Face Pull", "mg_shoulders"),
    ("ex_shoulder_press_machine", "Desenvolvimento Máquina", "mg_shoulders"),
    ("ex_landmine_press", "Landmine Press", "mg_shoulders"),
    # Biceps
    ("ex_barbell_curl", "Rosca Direta", "mg_biceps"),
    ("ex_dumbbell_curl", "Rosca Alternada", "mg_biceps"),
    ("ex_hammer_curl", "Rosca Martelo", "mg_biceps"),
    ("ex_preacher_curl", "Rosca Scott", "mg_biceps"),
    ("ex_concentration_curl", "Rosca Concentrada", "mg_biceps"),
    ("ex_incline_curl", "Rosca Inclinada", "mg_biceps"),
    ("ex_cable_curl", "Rosca na Polia", "mg_biceps"),
    ("ex_spider_curl", "Spider Curl", "mg_biceps"),
    ("ex_zottman_curl", "Rosca Zottman", "mg_biceps"),
    ("ex_chin_up", "Barra Fixa Supinada", "mg_biceps"),
    # Triceps
    ("ex_triceps_pushdown", "Tríceps Pulley", "mg_triceps"),
    ("ex_rope_pushdown", "Tríceps Corda", "mg_triceps"),
    ("ex_skull_crusher", "Tríceps Testa", "mg_triceps"),
    ("ex_overhead_extension", "Tríceps Francês", "mg_triceps"),
    ("ex_close_grip_bench", "Supina Fechada", "mg_triceps"),
    ("ex_dips", "Mergulho / Paralelas", "mg_triceps"),
    ("ex_kickback", "Tríceps Coice", "mg_triceps"),
    ("ex_diamond_pushup", "Flexão Diamante", "mg_triceps"),
    ("ex_bench_dips", "Tríceps Banco", "mg_triceps"),
    ("ex_jm_press", "JM Press", "mg_triceps"),
    # Core
    ("ex_plank", "Prancha Frontal", "mg_core"),
    ("ex_side_plank", "Prancha Lateral", "mg_core"),
    ("ex_crunch", "Abdominal Crunch", "mg_core"),
    ("ex_bicycle_crunch", "Abdominal Bicicleta", "mg_core"),
    ("ex_leg_raise", "Elevação de Pernas", "mg_core"),
    ("ex_cable_crunch", "Abdominal na Polia", "mg_core"),
    ("ex_russian_twist", "Russian Twist", "mg_core"),
    ("ex_dead_bug", "Dead Bug", "mg_core"),
    ("ex_bird_dog", "Bird Dog", "mg_core"),
    ("ex_pallof_press", "Pallof Press", "mg_core"),
    # Cardio
    ("ex_running", "Corrida", "mg_cardio"),
    ("ex_cycling", "Ciclismo", "mg_cardio"),
    ("ex_rowing_machine", "Remo Indoor", "mg_cardio"),
    ("ex_elliptical", "Elíptico", "mg_cardio"),
    ("ex_jump_rope", "Pular Corda", "mg_cardio"),
    ("ex_hiit", "HIIT", "mg_cardio"),
    # Mobility
    ("ex_dynamic_stretch", "Alongamento Dinâmico", "mg_core"),
    ("ex_cat_cow", "Cat-Cow", "mg_core"),
    ("ex_thoracic_rotation", "Rotação Torácica", "mg_core"),
    ("ex_hip_mobility_flow", "Fluxo de Mobilidade de Quadril", "mg_core"),
    ("ex_worlds_greatest_stretch", "World's Greatest Stretch", "mg_core"),
]

DEFAULT_EXERCISE_ASSETS = {
    "strength": "assets/exercises/modality_strength.svg",
    "cardio": "assets/exercises/modality_cardio.svg",
    "hiit": "assets/exercises/modality_hiit.svg",
    "mobility": "assets/exercises/modality_mobility.svg",
    "functional": "assets/exercises/modality_functional.svg",
    "recovery": "assets/exercises/modality_recovery.svg",
}

EXERCISE_METADATA: dict[str, dict[str, str]] = {
    "ex_running": {"modality": "cardio", "tracking_type": "distance"},
    "ex_cycling": {"modality": "cardio", "tracking_type": "distance"},
    "ex_rowing_machine": {"modality": "cardio", "tracking_type": "distance"},
    "ex_elliptical": {"modality": "cardio", "tracking_type": "distance"},
    "ex_jump_rope": {"modality": "cardio", "tracking_type": "time"},
    "ex_hiit": {"modality": "hiit", "tracking_type": "interval"},
    "ex_dynamic_stretch": {"modality": "mobility", "tracking_type": "time"},
    "ex_cat_cow": {"modality": "mobility", "tracking_type": "time"},
    "ex_thoracic_rotation": {"modality": "mobility", "tracking_type": "time"},
    "ex_hip_mobility_flow": {"modality": "mobility", "tracking_type": "session"},
    "ex_worlds_greatest_stretch": {"modality": "mobility", "tracking_type": "session"},
}


def resolve_exercise_profile(exercise_id: str) -> tuple[str, str, str]:
    metadata = EXERCISE_METADATA.get(exercise_id, {})
    modality = metadata.get("modality", "strength")
    tracking_type = metadata.get("tracking_type", "strength")
    image_asset = metadata.get(
        "image_asset",
        f"assets/exercises/library/{exercise_id}.svg",
    )
    return modality, tracking_type, image_asset
