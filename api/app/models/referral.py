"""IronLog API — Referral program models."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class ReferralCodeModel(SQLModel, table=True):
    __tablename__ = "referral_codes"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id", unique=True, index=True)
    code: str = Field(unique=True, index=True)
    created_at: datetime = Field(default_factory=utc_now_naive)


class ReferralClaimModel(SQLModel, table=True):
    __tablename__ = "referral_claims"

    id: str = Field(primary_key=True)
    referral_code_id: str = Field(foreign_key="referral_codes.id", index=True)
    referrer_user_id: str = Field(foreign_key="users.id", index=True)
    referred_user_id: str = Field(foreign_key="users.id", unique=True, index=True)
    reward_days: int = Field(default=7)
    status: str = Field(default="completed")
    created_at: datetime = Field(default_factory=utc_now_naive)
