# Skill: SQLModel Model (Codex)

## Purpose
Create a new SQLModel ORM model for IronLog following project patterns.

## Base Pattern

```python
# models/resource.py
from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class ResourceBase(SQLModel):
    name: str = Field(max_length=255)
    description: Optional[str] = Field(default=None)
    gym_id: int = Field(foreign_key="gyms.id", index=True)  # ALWAYS include
    is_active: bool = Field(default=True)


class Resource(ResourceBase, table=True):
    __tablename__ = "resources"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)


class ResourceCreate(ResourceBase):
    pass


class ResourceUpdate(SQLModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ResourceResponse(ResourceBase):
    id: int
    created_at: datetime
```

## Rules
- Always include `gym_id` with `foreign_key="gyms.id"` and `index=True`
- Separate `Base`, table model, `Create`, `Update`, `Response` schemas
- Use `Optional[type] = None` for nullable fields
- Add `index=True` for fields used in WHERE or JOIN
- After creating model, create corresponding Alembic migration
