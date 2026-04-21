"""IronLog API — Gym / multi-tenant models."""

from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field, Relationship

from app.core.datetime_utils import utc_now_naive


class GymModel(SQLModel, table=True):
    """Represents a gym (tenant) in the multi-tenant system."""

    __tablename__ = "gyms"

    id: str = Field(primary_key=True)
    name: str = Field(..., max_length=200)
    slug: str = Field(..., max_length=100, unique=True, index=True)
    status: str = Field(default="active", max_length=20, index=True)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)

    # Relationships
    memberships: list["GymMembershipModel"] = Relationship(back_populates="gym")


class GymMembershipModel(SQLModel, table=True):
    """Links a user to a gym with a role and optional permissions override."""

    __tablename__ = "gym_memberships"

    id: str = Field(primary_key=True)
    user_id: str = Field(..., foreign_key="users.id", index=True)
    gym_id: str = Field(..., foreign_key="gyms.id", index=True)
    role: str = Field(..., max_length=50, index=True)  # owner, manager, professional, staff
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)

    # Relationships
    gym: Optional[GymModel] = Relationship(back_populates="memberships")


class PermissionModel(SQLModel, table=True):
    """Granular capability per role and resource."""

    __tablename__ = "permissions"

    id: str = Field(primary_key=True)
    role: str = Field(..., max_length=50, index=True)
    resource: str = Field(..., max_length=100, index=True)
    action: str = Field(..., max_length=50, index=True)  # read, write, delete, manage

    class Config:
        unique_in_combination = ["role", "resource", "action"]
