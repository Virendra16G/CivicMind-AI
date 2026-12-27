"""Pydantic v2 schemas for citizen profile, consent, data export, and account deletion."""

import re
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.auth import SupportedLanguage

_MOBILE_PATTERN = re.compile(r"^[6-9]\d{9}$")

GenderType = Literal["male", "female", "other", "prefer_not_to_say"]
AreaType = Literal["rural", "urban", "semi_urban"]
CategoryType = Literal["General", "OBC", "SC", "ST", "VJNT", "SBC", "EWS", "SEBC"]
EducationLevel = Literal[
    "primary",
    "secondary",
    "higher_secondary",
    "diploma",
    "undergraduate",
    "postgraduate",
    "doctorate",
    "other",
]


class ConsentRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_version: str = "1.0"
    profile_storage_consent: bool = False
    profile_storage_consented_at: datetime | None = None
    ai_context_consent: bool = False
    ai_context_consented_at: datetime | None = None


class ProfileUpdateRequest(BaseModel):
    """Profile update payload. Sensitive fields require explicit consent; Aadhaar/PAN forbidden."""

    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    mobile_number: str | None = None
    state_code: str = Field(default="MH", min_length=2, max_length=10)
    district: str | None = Field(default=None, max_length=80)
    taluka: str | None = Field(default=None, max_length=80)
    area_type: AreaType | None = None
    preferred_language: SupportedLanguage | None = None

    # Optional eligibility attributes
    age: int | None = Field(default=None, ge=1, le=120)
    gender: GenderType | None = None
    education_level: EducationLevel | None = None
    occupation: str | None = Field(default=None, max_length=80)
    is_farmer: bool | None = None
    land_holding_acres: float | None = Field(default=None, ge=0.0, le=1000.0)
    is_domicile_maharashtra: bool | None = None

    # Sensitive socio-economic attributes (require profile_storage_consent == True)
    category: CategoryType | None = None
    annual_family_income: int | None = Field(default=None, ge=0, le=100_000_000)
    has_disability: bool | None = None
    is_bpl: bool | None = None

    # Explicit DPDP-aligned consent flags
    profile_storage_consent: bool | None = None
    ai_context_consent: bool | None = None

    @field_validator("mobile_number")
    @classmethod
    def validate_indian_mobile(cls, value: str | None) -> str | None:
        if value is None or value.strip() == "":
            return None
        cleaned = value.strip().replace(" ", "").replace("-", "")
        if cleaned.startswith("+91"):
            cleaned = cleaned[3:]
        if not _MOBILE_PATTERN.match(cleaned):
            raise ValueError("Mobile number must be a valid 10-digit Indian mobile number.")
        return cleaned

    @field_validator("state_code")
    @classmethod
    def normalize_state(cls, value: str) -> str:
        return value.strip().upper()


class ConsentUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile_storage_consent: bool | None = None
    ai_context_consent: bool | None = None


class LanguageUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preferred_language: SupportedLanguage


class AccountDeleteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(..., min_length=1, max_length=128)


class ProfileResponse(BaseModel):
    user_id: str
    full_name: str
    email: EmailStr
    mobile_number: str | None = None
    state_code: str = "MH"
    district: str | None = None
    taluka: str | None = None
    area_type: AreaType | None = None
    preferred_language: SupportedLanguage = "en"
    age: int | None = None
    gender: GenderType | None = None
    education_level: EducationLevel | None = None
    occupation: str | None = None
    is_farmer: bool | None = None
    land_holding_acres: float | None = None
    is_domicile_maharashtra: bool | None = None
    category: CategoryType | None = None
    annual_family_income: int | None = None
    has_disability: bool | None = None
    is_bpl: bool | None = None
    consent: ConsentRecord
    updated_at: datetime | None = None


class UserExportResponse(BaseModel):
    exported_at: datetime
    account: dict[str, Any]
    profile: dict[str, Any] | None
