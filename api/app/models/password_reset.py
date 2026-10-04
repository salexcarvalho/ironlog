"""IronLog API — Password reset token model."""

from datetime import datetime, timedelta

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class PasswordResetToken(SQLModel, table=True):
    __tablename__ = "password_reset_tokens"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    token_hash: str = Field(index=True)
    expires_at: datetime = Field()
    used: bool = Field(default=False)
    created_at: datetime = Field(default_factory=utc_now_naive)

    @staticmethod
    def generate_expires() -> datetime:
        return utc_now_naive() + timedelta(hours=1)
