"""IronLog API — Auth schemas (Pydantic models)."""

from typing import Literal

from pydantic import BaseModel, EmailStr, Field


# ── Request Schemas ──


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    device_id: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    device_id: str | None = None


class SocialLoginRequest(BaseModel):
    provider: Literal["google", "facebook", "apple"]
    provider_user_id: str = Field(..., min_length=2, max_length=255)
    email: EmailStr | None = None
    name: str | None = Field(default=None, min_length=2, max_length=100)
    avatar_url: str | None = None
    id_token: str | None = None
    device_id: str | None = None


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


# ── Response Schemas ──


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    avatar_url: str | None = None
    weekly_goal: int
    unit_system: str
    is_premium: bool
    yearly_goal: int = 0
    body_weight_kg: float | None = None
    created_at: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "bearer"


class AuthResponse(BaseModel):
    user: UserResponse
    tokens: TokenResponse


class TokensResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "bearer"


class MessageResponse(BaseModel):
    message: str
