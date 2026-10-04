"""IronLog API — Treino prescrito por profissional (`API_PLAN.md` §8.3)."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive

#: `assigned` | `in_progress` | `completed`. O aluno move o status; o
#: profissional só cria.
STATUS_DE_PRESCRICAO = ("assigned", "in_progress", "completed")


class AssignedWorkoutModel(SQLModel, table=True):
    """Treino que um profissional prescreveu para um aluno.

    Distinto de `workout_templates`: template é a ficha que a pessoa monta para
    si, prescrição tem dois donos — quem prescreveu e quem recebe — e cada um vê
    por uma rota diferente (§8.3 dá `/professionals/{id}/workouts` ao
    profissional e `/users/me/assigned-workouts` ao aluno).
    """

    __tablename__ = "assigned_workouts"

    id: str = Field(primary_key=True)
    professional_user_id: str = Field(foreign_key="users.id", index=True)
    student_user_id: str = Field(foreign_key="users.id", index=True)
    name: str = Field(max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    status: str = Field(default="assigned", max_length=20, index=True)
    progress_percent: int = Field(default=0)
    student_notes: str | None = Field(default=None, max_length=2000)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)
    completed_at: datetime | None = None


class AssignedWorkoutExerciseModel(SQLModel, table=True):
    """Exercício dentro de uma prescrição."""

    __tablename__ = "assigned_workout_exercises"

    id: str = Field(primary_key=True)
    assigned_workout_id: str = Field(foreign_key="assigned_workouts.id", index=True)
    exercise_id: str = Field(foreign_key="exercises.id")
    order_index: int
    target_sets: int | None = None
    target_reps: int | None = None
    target_weight_kg: float | None = None
    notes: str | None = Field(default=None, max_length=500)
