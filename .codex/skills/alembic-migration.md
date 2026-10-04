# Skill: Alembic Migration (Codex)

## Purpose
Create a new Alembic migration for IronLog schema changes.

## Rules
1. NEVER edit existing migration files in `api/alembic/versions/`
2. Always implement BOTH `upgrade()` and `downgrade()`
3. `downgrade()` with `pass` is rejected

## Naming
```
NNN_description_of_change.py
# e.g.: 011_add_notes_to_workout.py
```

## Pattern

```python
"""add notes to workout

Revision ID: abc123
Revises: prev_revision
Create Date: YYYY-MM-DD
"""
from alembic import op
import sqlalchemy as sa

revision = 'abc123'
down_revision = 'prev_revision'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('workouts', sa.Column('notes', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('workouts', 'notes')
```

## Validation
```bash
cd api && make db-migrate      # Test upgrade
cd api && make db-migrate-down # Test downgrade
cd api && make db-migrate      # Reapply to confirm
```

## Safety
- `NOT NULL` columns need `server_default` or data migration
- Foreign keys need corresponding index
- Backup before running in production: `make db-backup`
