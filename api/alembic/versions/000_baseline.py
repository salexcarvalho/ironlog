"""baseline: tabelas núcleo que nunca entraram em migration

Revision ID: 000_baseline
Revises:
Create Date: 2026-09-05

`alembic upgrade head` não funcionava em banco vazio. A primeira revisão era a
001, que cria `gym_memberships` com FK para `users` — e nenhuma migration criava
`users`. Metade do schema (19 das 37 tabelas: `users`, `exercises`,
`workout_sessions`, `consultations`, `gym_brandings`...) só existia porque
`init_db()`/`ensure_runtime_schema()` chamam `SQLModel.metadata.create_all` no
boot. As migrations carregavam só os deltas em cima de um schema que ninguém
versionava, e o comando que a documentação manda rodar quebrava na primeira
tabela.

Esta revisão é o retrato de antes da 001. As colunas que migrations posteriores
adicionam ficam **de fora** de propósito, para que o histórico continue
aplicando na ordem real: `users.is_superuser` (c906a90433c4),
`users.yearly_goal`/`body_weight_kg` (009), os assets de `gym_brandings` (010),
`muscle_groups.gym_id` (015), `exercises.description` (c4d04a4053cb),
`exercises.gym_id`/`source_exercise_id` e as colunas de governança de
`community_templates` (006, 008).

`social_preferences` não está aqui: ela nasce com a 002 — que criou a tabela com
o nome errado (`social_preferencess`). A 018 cria a certa.
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel

from alembic import op

revision: str = "000_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("email", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("password_hash", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("avatar_url", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("weekly_goal", sa.Integer(), nullable=False),
        sa.Column("unit_system", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("is_premium", sa.Boolean(), nullable=False),
        sa.Column("premium_expires_at", sa.DateTime(), nullable=True),
        sa.Column("device_id", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_table(
        "community_templates",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("author_user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("description", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("workouts_count", sa.Integer(), nullable=False),
        sa.Column("total_exercises", sa.Integer(), nullable=False),
        sa.Column("uses_count", sa.Integer(), nullable=False),
        sa.Column("rating", sa.Float(), nullable=False),
        sa.Column("is_professional", sa.Boolean(), nullable=False),
        sa.Column("payload_json", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["author_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_community_templates_author_user_id"), "community_templates", ["author_user_id"], unique=False
    )
    op.create_table(
        "gym_brandings",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("owner_user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("gym_name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("gym_slug", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("app_name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("primary_color_hex", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("secondary_color_hex", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("logo_url", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("support_url", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("onboarding_message", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_gym_brandings_gym_slug"), "gym_brandings", ["gym_slug"], unique=True)
    op.create_index(op.f("ix_gym_brandings_is_active"), "gym_brandings", ["is_active"], unique=False)
    op.create_index(op.f("ix_gym_brandings_owner_user_id"), "gym_brandings", ["owner_user_id"], unique=False)
    op.create_table(
        "muscle_groups",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("color_hex", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("token_hash", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("used", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_password_reset_tokens_token_hash"), "password_reset_tokens", ["token_hash"], unique=False)
    op.create_table(
        "professional_profiles",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("display_name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("headline", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("bio", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("specialties_csv", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("service_modes_csv", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("city", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("state", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("years_experience", sa.Integer(), nullable=True),
        sa.Column("session_price_brl", sa.Float(), nullable=True),
        sa.Column("contact_url", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("rating_avg", sa.Float(), nullable=False),
        sa.Column("rating_count", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_professional_profiles_city"), "professional_profiles", ["city"], unique=False)
    op.create_index(op.f("ix_professional_profiles_is_active"), "professional_profiles", ["is_active"], unique=False)
    op.create_index(op.f("ix_professional_profiles_state"), "professional_profiles", ["state"], unique=False)
    op.create_index(op.f("ix_professional_profiles_user_id"), "professional_profiles", ["user_id"], unique=True)
    op.create_table(
        "referral_codes",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("code", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_referral_codes_code"), "referral_codes", ["code"], unique=True)
    op.create_index(op.f("ix_referral_codes_user_id"), "referral_codes", ["user_id"], unique=True)
    op.create_table(
        "sync_log",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("entity_type", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("entity_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("action", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("local_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("payload", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("is_synced", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_sync_log_user_id"), "sync_log", ["user_id"], unique=False)
    op.create_table(
        "user_follows",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("follower_user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("followed_user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["followed_user_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["follower_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_user_follows_followed_user_id"), "user_follows", ["followed_user_id"], unique=False)
    op.create_index(op.f("ix_user_follows_follower_user_id"), "user_follows", ["follower_user_id"], unique=False)
    op.create_table(
        "user_levels",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("level", sa.Integer(), nullable=False),
        sa.Column("xp", sa.Integer(), nullable=False),
        sa.Column("title", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_table(
        "workout_sessions",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("template_id", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("total_volume_kg", sa.Float(), nullable=False),
        sa.Column("notes", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("is_synced", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_workout_sessions_user_id"), "workout_sessions", ["user_id"], unique=False)
    op.create_table(
        "consultations",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("client_user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("professional_user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("professional_profile_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("status", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("plan", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("topic", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("scheduled_at", sa.DateTime(), nullable=True),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.Column("last_message_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["client_user_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["professional_profile_id"],
            ["professional_profiles.id"],
        ),
        sa.ForeignKeyConstraint(
            ["professional_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_consultations_client_user_id"), "consultations", ["client_user_id"], unique=False)
    op.create_index(op.f("ix_consultations_last_message_at"), "consultations", ["last_message_at"], unique=False)
    op.create_index(
        op.f("ix_consultations_professional_profile_id"), "consultations", ["professional_profile_id"], unique=False
    )
    op.create_index(
        op.f("ix_consultations_professional_user_id"), "consultations", ["professional_user_id"], unique=False
    )
    op.create_index(op.f("ix_consultations_status"), "consultations", ["status"], unique=False)
    op.create_table(
        "exercises",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("muscle_group_id", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("modality", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("tracking_type", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("image_asset", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["muscle_group_id"],
            ["muscle_groups.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_exercises_modality"), "exercises", ["modality"], unique=False)
    op.create_index(op.f("ix_exercises_name"), "exercises", ["name"], unique=False)
    op.create_table(
        "referral_claims",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("referral_code_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("referrer_user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("referred_user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("reward_days", sa.Integer(), nullable=False),
        sa.Column("status", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["referral_code_id"],
            ["referral_codes.id"],
        ),
        sa.ForeignKeyConstraint(
            ["referred_user_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["referrer_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_referral_claims_referral_code_id"), "referral_claims", ["referral_code_id"], unique=False)
    op.create_index(op.f("ix_referral_claims_referred_user_id"), "referral_claims", ["referred_user_id"], unique=True)
    op.create_index(op.f("ix_referral_claims_referrer_user_id"), "referral_claims", ["referrer_user_id"], unique=False)
    op.create_table(
        "shared_workouts",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("workout_session_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("caption", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("image_url", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("likes_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["workout_session_id"],
            ["workout_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_shared_workouts_user_id"), "shared_workouts", ["user_id"], unique=False)
    op.create_index(
        op.f("ix_shared_workouts_workout_session_id"), "shared_workouts", ["workout_session_id"], unique=False
    )
    op.create_table(
        "consultation_messages",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("consultation_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("sender_user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("content", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("kind", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["consultation_id"],
            ["consultations.id"],
        ),
        sa.ForeignKeyConstraint(
            ["sender_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_consultation_messages_consultation_id"), "consultation_messages", ["consultation_id"], unique=False
    )
    op.create_index(
        op.f("ix_consultation_messages_sender_user_id"), "consultation_messages", ["sender_user_id"], unique=False
    )
    op.create_table(
        "shared_workout_likes",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("shared_workout_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["shared_workout_id"],
            ["shared_workouts.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_shared_workout_likes_shared_workout_id"), "shared_workout_likes", ["shared_workout_id"], unique=False
    )
    op.create_index(op.f("ix_shared_workout_likes_user_id"), "shared_workout_likes", ["user_id"], unique=False)
    op.create_table(
        "workout_session_exercises",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("session_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("exercise_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=True),
        sa.Column("reps", sa.Integer(), nullable=True),
        sa.Column("sets", sa.Integer(), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("notes", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["exercise_id"],
            ["exercises.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["workout_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_workout_session_exercises_session_id"), "workout_session_exercises", ["session_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_workout_session_exercises_session_id"), table_name="workout_session_exercises")
    op.drop_table("workout_session_exercises")
    op.drop_index(op.f("ix_shared_workout_likes_shared_workout_id"), table_name="shared_workout_likes")
    op.drop_index(op.f("ix_shared_workout_likes_user_id"), table_name="shared_workout_likes")
    op.drop_table("shared_workout_likes")
    op.drop_index(op.f("ix_consultation_messages_consultation_id"), table_name="consultation_messages")
    op.drop_index(op.f("ix_consultation_messages_sender_user_id"), table_name="consultation_messages")
    op.drop_table("consultation_messages")
    op.drop_index(op.f("ix_shared_workouts_user_id"), table_name="shared_workouts")
    op.drop_index(op.f("ix_shared_workouts_workout_session_id"), table_name="shared_workouts")
    op.drop_table("shared_workouts")
    op.drop_index(op.f("ix_referral_claims_referral_code_id"), table_name="referral_claims")
    op.drop_index(op.f("ix_referral_claims_referred_user_id"), table_name="referral_claims")
    op.drop_index(op.f("ix_referral_claims_referrer_user_id"), table_name="referral_claims")
    op.drop_table("referral_claims")
    op.drop_index(op.f("ix_exercises_modality"), table_name="exercises")
    op.drop_index(op.f("ix_exercises_name"), table_name="exercises")
    op.drop_table("exercises")
    op.drop_index(op.f("ix_consultations_client_user_id"), table_name="consultations")
    op.drop_index(op.f("ix_consultations_last_message_at"), table_name="consultations")
    op.drop_index(op.f("ix_consultations_professional_profile_id"), table_name="consultations")
    op.drop_index(op.f("ix_consultations_professional_user_id"), table_name="consultations")
    op.drop_index(op.f("ix_consultations_status"), table_name="consultations")
    op.drop_table("consultations")
    op.drop_index(op.f("ix_workout_sessions_user_id"), table_name="workout_sessions")
    op.drop_table("workout_sessions")
    op.drop_table("user_levels")
    op.drop_index(op.f("ix_user_follows_followed_user_id"), table_name="user_follows")
    op.drop_index(op.f("ix_user_follows_follower_user_id"), table_name="user_follows")
    op.drop_table("user_follows")
    op.drop_index(op.f("ix_sync_log_user_id"), table_name="sync_log")
    op.drop_table("sync_log")
    op.drop_index(op.f("ix_referral_codes_code"), table_name="referral_codes")
    op.drop_index(op.f("ix_referral_codes_user_id"), table_name="referral_codes")
    op.drop_table("referral_codes")
    op.drop_index(op.f("ix_professional_profiles_city"), table_name="professional_profiles")
    op.drop_index(op.f("ix_professional_profiles_is_active"), table_name="professional_profiles")
    op.drop_index(op.f("ix_professional_profiles_state"), table_name="professional_profiles")
    op.drop_index(op.f("ix_professional_profiles_user_id"), table_name="professional_profiles")
    op.drop_table("professional_profiles")
    op.drop_index(op.f("ix_password_reset_tokens_token_hash"), table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")
    op.drop_table("muscle_groups")
    op.drop_index(op.f("ix_gym_brandings_gym_slug"), table_name="gym_brandings")
    op.drop_index(op.f("ix_gym_brandings_is_active"), table_name="gym_brandings")
    op.drop_index(op.f("ix_gym_brandings_owner_user_id"), table_name="gym_brandings")
    op.drop_table("gym_brandings")
    op.drop_index(op.f("ix_community_templates_author_user_id"), table_name="community_templates")
    op.drop_table("community_templates")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
