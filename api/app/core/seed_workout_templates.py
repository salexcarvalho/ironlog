"""Automatic seed for global workout templates catalog (20 items)."""

from __future__ import annotations

import uuid

from sqlalchemy import and_, delete, select

from app.core.database import async_session_factory
from app.core.datetime_utils import utc_now_naive
from app.models.exercise import ExerciseModel
from app.models.workout import WorkoutTemplateExerciseModel, WorkoutTemplateModel

TEMPLATES: list[dict] = [
    {
        "name": "Hipertrofia A — Base",
        "category": "Hipertrofia",
        "intensity": "Iniciante",
        "description": "Treino full body para adaptação.",
        "exercises": ["ex_squat_barbell", "ex_bench_barbell", "ex_lat_pulldown", "ex_plank"],
    },
    {
        "name": "Hipertrofia B — Progressão",
        "category": "Hipertrofia",
        "intensity": "Intermediário",
        "description": "Divisão superior/inferior com progressão linear.",
        "exercises": [
            "ex_incline_dumbbell",
            "ex_barbell_row",
            "ex_leg_press",
            "ex_lateral_raise",
            "ex_triceps_pushdown",
        ],
    },
    {
        "name": "Hipertrofia C — Volume",
        "category": "Hipertrofia",
        "intensity": "Avançado",
        "description": "Maior volume semanal e foco em falha controlada.",
        "exercises": [
            "ex_front_squat",
            "ex_bench_dumbbell",
            "ex_tbar_row",
            "ex_arnold_press",
            "ex_preacher_curl",
            "ex_rope_pushdown",
        ],
    },
    {
        "name": "Hipertrofia D — Upper Focus",
        "category": "Hipertrofia",
        "intensity": "Intermediário",
        "description": "Ênfase em peitoral, costas e ombros.",
        "exercises": ["ex_bench_barbell", "ex_incline_barbell", "ex_barbell_row", "ex_face_pull", "ex_barbell_curl"],
    },
    {
        "name": "Força A — Fundamentação",
        "category": "Força",
        "intensity": "Iniciante",
        "description": "Prioriza padrões básicos de força.",
        "exercises": ["ex_squat_barbell", "ex_ohp_barbell", "ex_seated_row", "ex_dead_bug"],
    },
    {
        "name": "Força B — 5x5",
        "category": "Força",
        "intensity": "Intermediário",
        "description": "Estratégia clássica 5x5.",
        "exercises": ["ex_squat_barbell", "ex_bench_barbell", "ex_barbell_row", "ex_ohp_barbell"],
    },
    {
        "name": "Força C — Power Split",
        "category": "Força",
        "intensity": "Avançado",
        "description": "Microciclos de força com variação de intensidade.",
        "exercises": [
            "ex_front_squat",
            "ex_close_grip_bench",
            "ex_tbar_row",
            "ex_hack_squat",
            "ex_calf_raise_standing",
        ],
    },
    {
        "name": "Força D — Lower Dom",
        "category": "Força",
        "intensity": "Intermediário",
        "description": "Ênfase em membros inferiores e core.",
        "exercises": ["ex_leg_press", "ex_stiff", "ex_leg_extension", "ex_leg_curl_seated", "ex_plank"],
    },
    {
        "name": "Emagrecimento A — Start",
        "category": "Emagrecimento",
        "intensity": "Iniciante",
        "description": "Circuito leve para iniciar gasto calórico.",
        "exercises": ["ex_running", "ex_jump_rope", "ex_crunch", "ex_bird_dog"],
    },
    {
        "name": "Emagrecimento B — Metabólico",
        "category": "Emagrecimento",
        "intensity": "Intermediário",
        "description": "Combina força + cardio em blocos curtos.",
        "exercises": ["ex_hiit", "ex_bench_dumbbell", "ex_lunge", "ex_rowing_machine", "ex_russian_twist"],
    },
    {
        "name": "Emagrecimento C — Alta Densidade",
        "category": "Emagrecimento",
        "intensity": "Avançado",
        "description": "Baixo descanso e alta densidade.",
        "exercises": ["ex_hiit", "ex_running", "ex_bulgarian_split", "ex_push_up", "ex_cable_crunch"],
    },
    {
        "name": "Emagrecimento D — Híbrido",
        "category": "Emagrecimento",
        "intensity": "Intermediário",
        "description": "Sessões híbridas de condicionamento.",
        "exercises": ["ex_elliptical", "ex_leg_press", "ex_lat_pulldown", "ex_jump_rope", "ex_plank"],
    },
    {
        "name": "Funcional A — Base",
        "category": "Funcional",
        "intensity": "Iniciante",
        "description": "Padrões funcionais e mobilidade básica.",
        "exercises": ["ex_dynamic_stretch", "ex_lunge", "ex_push_up", "ex_bird_dog"],
    },
    {
        "name": "Funcional B — Core & Flow",
        "category": "Funcional",
        "intensity": "Intermediário",
        "description": "Foco em core, estabilidade e fluidez.",
        "exercises": ["ex_worlds_greatest_stretch", "ex_pallof_press", "ex_russian_twist", "ex_side_plank"],
    },
    {
        "name": "Funcional C — Performance",
        "category": "Funcional",
        "intensity": "Avançado",
        "description": "Desenvolvimento atlético com alta exigência.",
        "exercises": ["ex_hiit", "ex_jump_rope", "ex_landmine_press", "ex_bulgarian_split", "ex_plank"],
    },
    {
        "name": "Funcional D — Recuperação Ativa",
        "category": "Funcional",
        "intensity": "Iniciante",
        "description": "Treino funcional para dias leves.",
        "exercises": ["ex_cat_cow", "ex_thoracic_rotation", "ex_hip_mobility_flow", "ex_bird_dog"],
    },
    {
        "name": "Cardio A — Base Aeróbica",
        "category": "Cardio",
        "intensity": "Iniciante",
        "description": "Construção de resistência aeróbica.",
        "exercises": ["ex_running", "ex_cycling", "ex_elliptical"],
    },
    {
        "name": "Cardio B — HIIT Express",
        "category": "Cardio",
        "intensity": "Intermediário",
        "description": "Sessões intervaladas rápidas.",
        "exercises": ["ex_hiit", "ex_jump_rope", "ex_rowing_machine"],
    },
    {
        "name": "Cardio C — Endurance",
        "category": "Cardio",
        "intensity": "Avançado",
        "description": "Volume alto e ritmo contínuo.",
        "exercises": ["ex_running", "ex_cycling", "ex_rowing_machine", "ex_elliptical"],
    },
    {
        "name": "Cardio D — Condicionamento",
        "category": "Cardio",
        "intensity": "Intermediário",
        "description": "Cardio com variação de estímulo.",
        "exercises": ["ex_hiit", "ex_running", "ex_jump_rope", "ex_cycling"],
    },
]


async def seed_workout_templates_catalog() -> tuple[int, int, int]:
    """Seed/update 20 global workout templates.

    Returns:
        (created, updated, skipped)
    """
    async with async_session_factory() as session:
        exercise_rows = await session.execute(select(ExerciseModel.id))
        existing_ex_ids = set(exercise_rows.scalars().all())

        created = 0
        updated = 0
        skipped = 0

        for item in TEMPLATES:
            ex_ids = [ex_id for ex_id in item["exercises"] if ex_id in existing_ex_ids]
            if not ex_ids:
                skipped += 1
                continue

            existing_result = await session.execute(
                select(WorkoutTemplateModel).where(
                    and_(
                        WorkoutTemplateModel.user_id.is_(None),
                        WorkoutTemplateModel.name == item["name"],
                        WorkoutTemplateModel.category == item["category"],
                        WorkoutTemplateModel.intensity == item["intensity"],
                    )
                )
            )
            template = existing_result.scalar_one_or_none()
            if template is None:
                template = WorkoutTemplateModel(
                    id=f"tpl_seed_{uuid.uuid4().hex[:10]}",
                    user_id=None,
                    name=item["name"],
                    description=item["description"],
                    category=item["category"],
                    intensity=item["intensity"],
                    is_public=True,
                    use_count=0,
                    created_at=utc_now_naive(),
                    updated_at=utc_now_naive(),
                )
                session.add(template)
                await session.flush()
                created += 1
            else:
                template.description = item["description"]
                template.is_public = True
                template.updated_at = utc_now_naive()
                await session.execute(
                    delete(WorkoutTemplateExerciseModel).where(WorkoutTemplateExerciseModel.template_id == template.id)
                )
                updated += 1

            for idx, exercise_id in enumerate(ex_ids):
                session.add(
                    WorkoutTemplateExerciseModel(
                        id=f"tplex_seed_{uuid.uuid4().hex[:10]}",
                        template_id=template.id,
                        exercise_id=exercise_id,
                        order_index=idx,
                        default_sets=3,
                        default_reps=10,
                        default_weight=None,
                    )
                )

        await session.commit()

    return created, updated, skipped
