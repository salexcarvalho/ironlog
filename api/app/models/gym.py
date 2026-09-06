"""IronLog API — Gym / multi-tenant models."""

from datetime import datetime

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel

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
    gym: GymModel | None = Relationship(back_populates="memberships")


class PermissionModel(SQLModel, table=True):
    """Granular capability per role and resource."""

    __tablename__ = "permissions"

    # `class Config: unique_in_combination` não existe no SQLModel nem no
    # Pydantic: era ignorado em silêncio. A unicidade só existia porque a
    # migration 001 a criava, então banco nascido de `create_all` não tinha a
    # restrição e banco nascido de migration tinha — a mesma aplicação com dois
    # schemas. O nome é o mesmo da migration para os dois caminhos convergirem.
    __table_args__ = (UniqueConstraint("role", "resource", "action", name="uq_permission_role_resource_action"),)

    id: str = Field(primary_key=True)
    role: str = Field(..., max_length=50, index=True)
    resource: str = Field(..., max_length=100, index=True)
    action: str = Field(..., max_length=50, index=True)  # read, write, delete, manage
