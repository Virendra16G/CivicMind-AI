"""Pydantic v2 schemas for authentication, tokens, and user identity."""

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

UserRole = Literal["citizen", "content_manager", "admin"]
SupportedLanguage = Literal["en", "mr"]

_PASSWORD_UPPER = re.compile(r"[A-Z]")
_PASSWORD_LOWER = re.compile(r"[a-z]")
_PASSWORD_DIGIT = re.compile(r"\d")


def _validate_strong_password(value: str) -> str:
    if len(value) < 8 or len(value) > 128:
        raise ValueError("Password must be between 8 and 128 characters long.")
    if not (
        _PASSWORD_UPPER.search(value)
        and _PASSWORD_LOWER.search(value)
        and _PASSWORD_DIGIT.search(value)
    ):
        raise ValueError(
            "Password must include at least one uppercase letter, "
            "one lowercase letter, and one digit."
        )
    return value


class RegisterRequest(BaseModel):
    """Citizen self-registration payload. Extra fields (including role) are strictly forbidden."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    preferred_language: SupportedLanguage = "en"

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 characters.")
        return cleaned

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return _validate_strong_password(value)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """Used by cookie-less Mobile clients. Web clients send HttpOnly cookie + X-CSRF-Token."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str | None = None


class LogoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    refresh_token: str | None = None


class ForgotPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return _validate_strong_password(value)


class VerifyEmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=16, max_length=256)


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    preferred_language: SupportedLanguage
    is_active: bool
    is_verified: bool
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    refresh_token: str | None = None
    user: UserPublic


class RegisterResponse(BaseModel):
    message: str
    user: UserPublic
    dev_verification_token: str | None = None


class MessageResponse(BaseModel):
    message: str
    dev_token: str | None = None
