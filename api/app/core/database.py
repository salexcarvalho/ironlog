"""IronLog API — Database configuration with SQLAlchemy."""

import json
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

import app.models  # noqa: F401  # registers all tables on SQLModel.metadata before create_all()
from app.core.config import settings

# ── Async Engine ──

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# ── Dependency ──


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide an async database session."""
    async with async_session_factory() as session:
        yield session


# ── Init DB ──


async def init_db() -> None:
    """Create all tables and seed default data (development only)."""
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
        await conn.run_sync(_ensure_exercise_columns)
        await conn.run_sync(_ensure_community_template_columns)
        await conn.run_sync(_migrate_consultation_statuses)

    # Seed muscle groups and exercises
    await _seed_exercises()
    await _seed_training_templates()


async def ensure_runtime_schema() -> None:
    """Ensure all runtime tables/columns exist for environments without migrations."""
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
        await conn.run_sync(_ensure_exercise_columns)
        await conn.run_sync(_ensure_community_template_columns)
        await conn.run_sync(_migrate_consultation_statuses)
    await _seed_exercises()
    await _seed_training_templates()


async def ensure_exercise_schema() -> None:
    """Backward-compatible helper used by exercises router."""
    async with engine.begin() as conn:
        await conn.run_sync(_ensure_exercise_columns)


async def seed_core_reference_data() -> None:
    """Seed baseline reference data (muscle groups + exercises)."""
    await _seed_exercises()
    await _seed_training_templates()


async def seed_global_community_templates() -> None:
    """Seed approved global community templates."""
    await _seed_training_templates()


def _ensure_exercise_columns(connection) -> None:
    """Add exercise columns introduced after table creation (dev fallback)."""
    inspector = inspect(connection)
    columns = {c["name"] for c in inspector.get_columns("exercises")}
    statements: list[str] = []

    if "modality" not in columns:
        statements.append(
            "ALTER TABLE exercises ADD COLUMN modality VARCHAR NOT NULL DEFAULT 'strength'"
        )
    if "tracking_type" not in columns:
        statements.append(
            "ALTER TABLE exercises ADD COLUMN tracking_type VARCHAR NOT NULL DEFAULT 'strength'"
        )
    if "image_asset" not in columns:
        statements.append("ALTER TABLE exercises ADD COLUMN image_asset VARCHAR")

    for statement in statements:
        connection.execute(text(statement))

    # Backfill for existing rows.
    connection.execute(
        text(
            "UPDATE exercises SET modality = 'strength' "
            "WHERE modality IS NULL OR modality = ''"
        )
    )
    connection.execute(
        text(
            "UPDATE exercises SET tracking_type = 'strength' "
            "WHERE tracking_type IS NULL OR tracking_type = ''"
        )
    )
    connection.execute(
        text(
            "UPDATE exercises SET modality = 'cardio', tracking_type = 'distance' "
            "WHERE id IN ('ex_running','ex_cycling','ex_rowing_machine','ex_elliptical')"
        )
    )
    connection.execute(
        text(
            "UPDATE exercises SET modality = 'cardio', tracking_type = 'time' "
            "WHERE id = 'ex_jump_rope'"
        )
    )
    connection.execute(
        text(
            "UPDATE exercises SET modality = 'hiit', tracking_type = 'interval' "
            "WHERE id = 'ex_hiit'"
        )
    )
    connection.execute(
        text(
            "UPDATE exercises SET modality = 'mobility', tracking_type = 'time' "
            "WHERE id IN ('ex_dynamic_stretch','ex_cat_cow','ex_thoracic_rotation')"
        )
    )
    connection.execute(
        text(
            "UPDATE exercises SET modality = 'mobility', tracking_type = 'session' "
            "WHERE id IN ('ex_hip_mobility_flow','ex_worlds_greatest_stretch')"
        )
    )
    connection.execute(
        text(
            "UPDATE exercises SET image_asset = 'assets/exercises/library/' || id || '.svg' "
            "WHERE id LIKE 'ex_%' AND id NOT LIKE 'ex_custom_%'"
        )
    )
    connection.execute(
        text(
            "UPDATE exercises SET image_asset = CASE "
            "WHEN modality = 'cardio' THEN 'assets/exercises/modality_cardio.svg' "
            "WHEN modality = 'hiit' THEN 'assets/exercises/modality_hiit.svg' "
            "WHEN modality = 'mobility' THEN 'assets/exercises/modality_mobility.svg' "
            "WHEN modality = 'functional' THEN 'assets/exercises/modality_functional.svg' "
            "WHEN modality = 'recovery' THEN 'assets/exercises/modality_recovery.svg' "
            "ELSE 'assets/exercises/modality_strength.svg' END "
            "WHERE image_asset IS NULL OR image_asset = ''"
        )
    )


def _ensure_community_template_columns(connection) -> None:
    """Add governed-catalog columns to community templates if missing."""
    inspector = inspect(connection)
    columns = {c["name"] for c in inspector.get_columns("community_templates")}

    statements: list[str] = []
    if "gym_id" not in columns:
        statements.append("ALTER TABLE community_templates ADD COLUMN gym_id VARCHAR")
    if "approval_status" not in columns:
        statements.append(
            "ALTER TABLE community_templates ADD COLUMN approval_status VARCHAR NOT NULL DEFAULT 'approved'"
        )
    if "approved_by_user_id" not in columns:
        statements.append("ALTER TABLE community_templates ADD COLUMN approved_by_user_id VARCHAR")
    if "approved_at" not in columns:
        statements.append("ALTER TABLE community_templates ADD COLUMN approved_at TIMESTAMP")
    if "source" not in columns:
        statements.append(
            "ALTER TABLE community_templates ADD COLUMN source VARCHAR NOT NULL DEFAULT 'global'"
        )

    for statement in statements:
        connection.execute(text(statement))

    connection.execute(
        text(
            "UPDATE community_templates "
            "SET approval_status = COALESCE(NULLIF(approval_status, ''), 'approved')"
        )
    )
    connection.execute(
        text(
            "UPDATE community_templates "
            "SET source = CASE "
            "WHEN source IS NULL OR source = '' THEN "
            "  CASE WHEN gym_id IS NULL THEN 'global' ELSE 'gym' END "
            "ELSE source END"
        )
    )


def _migrate_consultation_statuses(connection) -> None:
    """Normalize legacy consultation statuses to canonical values."""
    connection.execute(
        text(
            "UPDATE consultations SET status = 'confirmed' "
            "WHERE status IN ('active', 'accepted', 'in_progress')"
        )
    )
    connection.execute(
        text(
            "UPDATE consultations SET status = 'pending' "
            "WHERE status IN ('requested', 'new')"
        )
    )
    connection.execute(
        text(
            "UPDATE consultations SET status = 'cancelled' "
            "WHERE status IN ('canceled', 'declined')"
        )
    )
    connection.execute(
        text(
            "UPDATE consultations SET status = 'completed' "
            "WHERE status IN ('done', 'closed')"
        )
    )


async def _seed_exercises() -> None:
    """Seed missing muscle groups/exercises without duplicating existing rows."""
    from sqlalchemy import select

    from app.core.seed_data import EXERCISES, MUSCLE_GROUPS, resolve_exercise_profile
    from app.models.exercise import ExerciseModel, MuscleGroupModel

    async with async_session_factory() as session:
        existing_mg_ids = set(
            (
                await session.execute(select(MuscleGroupModel.id))
            ).scalars().all()
        )
        existing_ex_ids = set(
            (
                await session.execute(select(ExerciseModel.id))
            ).scalars().all()
        )

        missing_muscle_groups = [
            (mg_id, mg_name, mg_color)
            for mg_id, mg_name, mg_color in MUSCLE_GROUPS
            if mg_id not in existing_mg_ids
        ]
        for mg_id, mg_name, mg_color in missing_muscle_groups:
            session.add(MuscleGroupModel(id=mg_id, name=mg_name, color_hex=mg_color))

        # Flush parent rows first to satisfy FK on exercises.
        if missing_muscle_groups:
            await session.flush()
            existing_mg_ids.update(mg_id for mg_id, _, _ in missing_muscle_groups)

        missing_exercises = [
            (ex_id, ex_name, ex_mg)
            for ex_id, ex_name, ex_mg in EXERCISES
            if ex_id not in existing_ex_ids and ex_mg in existing_mg_ids
        ]
        for ex_id, ex_name, ex_mg in missing_exercises:
            modality, tracking_type, image_asset = resolve_exercise_profile(ex_id)
            session.add(
                ExerciseModel(
                    id=ex_id,
                    name=ex_name,
                    muscle_group_id=ex_mg,
                    modality=modality,
                    tracking_type=tracking_type,
                    image_asset=image_asset,
                )
            )

        if missing_muscle_groups or missing_exercises:
            await session.commit()


async def _seed_training_templates() -> None:
    """Seed approved global training templates for hybrid catalog."""
    from sqlalchemy import select

    from app.models.social import CommunityTemplateModel
    from app.models.user import UserModel

    seed_author_email = settings.seed_dashboard_admin_email.strip().lower()
    async with async_session_factory() as session:
        user_result = await session.execute(
            select(UserModel).where(UserModel.email == seed_author_email)
        )
        author = user_result.scalar_one_or_none()
        if author is None:
            return

        templates = [
            {
                "name": "Força 4x Semana",
                "description": "Divisão superior/inferior com foco em progressão de carga.",
                "source": "global",
                "workouts_count": 4,
                "total_exercises": 18,
                "payload": {
                    "blocks": [
                        {"name": "Upper A", "exercises": ["ex_bench_barbell", "ex_barbell_row", "ex_ohp_barbell"]},
                        {
                            "name": "Lower A",
                            "exercises": ["ex_squat_barbell", "ex_leg_press", "ex_calf_raise_standing"],
                        },
                    ]
                },
            },
            {
                "name": "Cardio HIIT 3x Semana",
                "description": "Treino intervalado para condicionamento e queima calórica.",
                "source": "global",
                "workouts_count": 3,
                "total_exercises": 8,
                "payload": {
                    "blocks": [
                        {"name": "HIIT Run", "exercises": ["ex_hiit", "ex_running", "ex_jump_rope"]},
                        {"name": "HIIT Bike", "exercises": ["ex_hiit", "ex_cycling"]},
                    ]
                },
            },
            {
                "name": "Mobilidade e Recuperação",
                "description": "Rotina curta de mobilidade para dias de recuperação.",
                "source": "global",
                "workouts_count": 2,
                "total_exercises": 10,
                "payload": {
                    "blocks": [
                        {
                            "name": "Flow A",
                            "exercises": ["ex_dynamic_stretch", "ex_cat_cow", "ex_worlds_greatest_stretch"],
                        },
                        {
                            "name": "Flow B",
                            "exercises": ["ex_hip_mobility_flow", "ex_thoracic_rotation", "ex_bird_dog"],
                        },
                    ]
                },
            },
        ]

        changed = False
        for template in templates:
            existing_result = await session.execute(
                select(CommunityTemplateModel)
                .where(
                    CommunityTemplateModel.author_user_id == author.id,
                    CommunityTemplateModel.name == template["name"],
                )
                .order_by(
                    CommunityTemplateModel.updated_at.desc(),
                    CommunityTemplateModel.created_at.desc(),
                    CommunityTemplateModel.id.desc(),
                )
            )
            existing_rows = existing_result.scalars().all()
            existing = existing_rows[0] if existing_rows else None
            payload_json = json.dumps(template["payload"], ensure_ascii=False)

            if existing:
                # Keep one canonical row and remove accidental duplicates from past seeds.
                for duplicate in existing_rows[1:]:
                    await session.delete(duplicate)
                existing.description = template["description"]
                existing.workouts_count = template["workouts_count"]
                existing.total_exercises = template["total_exercises"]
                existing.payload_json = payload_json
                existing.source = template["source"]
                existing.approval_status = "approved"
                existing.approved_by_user_id = author.id
                existing.approved_at = existing.approved_at or datetime.utcnow()
                existing.updated_at = datetime.utcnow()
            else:
                session.add(
                    CommunityTemplateModel(
                        id=f"ct_seed_{uuid.uuid4().hex[:10]}",
                        author_user_id=author.id,
                        gym_id=None,
                        name=template["name"],
                        description=template["description"],
                        workouts_count=template["workouts_count"],
                        total_exercises=template["total_exercises"],
                        payload_json=payload_json,
                        source=template["source"],
                        approval_status="approved",
                        approved_by_user_id=author.id,
                        approved_at=datetime.utcnow(),
                    )
                )
            changed = True

        if changed:
            await session.commit()
