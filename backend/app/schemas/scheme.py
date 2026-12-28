"""Pydantic v2 schemas for schemes, eligibility checks, saved schemes, and recently viewed."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

SchemeDomain = Literal["scholarship", "agriculture", "welfare"]
SchemeLevel = Literal["state", "central"]
SchemeStatus = Literal[
    "draft",
    "pending_review",
    "verified",
    "published",
    "rejected",
    "expired",
    "withdrawn",
    "needs_reverification",
    "archived",
]
VerificationStatus = Literal[
    "draft",
    "pending_review",
    "allowlisted_unreviewed",
    "verified",
    "rejected",
    "expired",
    "withdrawn",
    "needs_reverification",
    "stale",
    "archived",
]
DataOrigin = Literal["verified_official", "sample_development"]
SavedStatus = Literal["saved", "in_progress", "applied"]


class BilingualText(BaseModel):
    en: str = Field(..., min_length=1)
    mr: str = Field(..., min_length=1)


class BilingualList(BaseModel):
    en: list[str] = Field(default_factory=list)
    mr: list[str] = Field(default_factory=list)


class RequiredDocumentItem(BaseModel):
    name: BilingualText
    mandatory: bool = True


class EligibilityRules(BaseModel):
    state_codes: list[str] = Field(default_factory=lambda: ["MH"])
    domicile_required: bool = False
    min_age: int | None = None
    max_age: int | None = None
    genders: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    max_annual_income: int | None = None
    education_levels: list[str] = Field(default_factory=list)
    farmer_only: bool = False
    max_land_acres: float | None = None
    disability_required: bool = False
    bpl_required: bool = False
    custom_conditions: BilingualList = Field(default_factory=BilingualList)


class SchemeCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str = Field(..., min_length=3, max_length=140, pattern=r"^[a-z0-9-]+$")
    domain: SchemeDomain
    sub_category: str = Field(..., min_length=2, max_length=60)
    level: SchemeLevel = "state"
    state_code: str = Field(default="MH", min_length=2, max_length=10)
    is_sample_record: bool = False
    department: BilingualText
    title: BilingualText
    summary: BilingualText
    benefits: BilingualList = Field(default_factory=BilingualList)
    eligibility_rules: EligibilityRules = Field(default_factory=EligibilityRules)
    required_documents: list[RequiredDocumentItem] = Field(default_factory=list)
    application_process: BilingualList = Field(default_factory=BilingualList)
    important_dates: BilingualText | None = None
    official_url: HttpUrl
    deadline: datetime | None = None
    is_rolling_deadline: bool = False
    tags: list[str] = Field(default_factory=list)
    crop_categories: list[str] = Field(default_factory=list)
    status: SchemeStatus = "draft"
    source_name: str | None = Field(default=None, max_length=200)
    source_verification_status: VerificationStatus = "draft"


class SchemeUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sub_category: str | None = Field(default=None, min_length=2, max_length=60)
    level: SchemeLevel | None = None
    state_code: str | None = Field(default=None, min_length=2, max_length=10)
    department: BilingualText | None = None
    title: BilingualText | None = None
    summary: BilingualText | None = None
    benefits: BilingualList | None = None
    eligibility_rules: EligibilityRules | None = None
    required_documents: list[RequiredDocumentItem] | None = None
    application_process: BilingualList | None = None
    important_dates: BilingualText | None = None
    official_url: HttpUrl | None = None
    deadline: datetime | None = None
    is_rolling_deadline: bool | None = None
    tags: list[str] | None = None
    crop_categories: list[str] | None = None
    status: SchemeStatus | None = None
    source_name: str | None = Field(default=None, max_length=200)
    source_verification_status: VerificationStatus | None = None


class SchemeResponse(BaseModel):
    id: str
    slug: str
    domain: SchemeDomain
    sub_category: str
    level: SchemeLevel
    state_code: str
    is_sample_record: bool = False
    department: BilingualText
    title: BilingualText
    summary: BilingualText
    benefits: BilingualList
    eligibility_rules: EligibilityRules
    required_documents: list[RequiredDocumentItem]
    application_process: BilingualList
    important_dates: BilingualText | None = None
    official_url: str
    deadline: datetime | None = None
    is_rolling_deadline: bool = False
    tags: list[str] = Field(default_factory=list)
    crop_categories: list[str] = Field(default_factory=list)
    status: SchemeStatus = "published"
    data_origin: DataOrigin = "verified_official"
    is_expired: bool = False
    source_name: str | None = None
    source_verification_status: VerificationStatus
    last_verified_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class SchemeWorkflowActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(..., min_length=5, max_length=300)


class SchemeStatusTransitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["expired", "withdrawn", "needs_reverification", "archived"]
    reason: str = Field(..., min_length=5, max_length=300)


class SchemeListResponse(BaseModel):
    items: list[SchemeResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class EligibilityCheckInput(BaseModel):
    """Optional ad-hoc eligibility input (overrides or substitutes saved profile)."""

    model_config = ConfigDict(extra="forbid")

    state_code: str | None = None
    is_domicile_maharashtra: bool | None = None
    age: int | None = Field(default=None, ge=1, le=120)
    gender: str | None = None
    category: str | None = None
    annual_family_income: int | None = Field(default=None, ge=0)
    education_level: str | None = None
    is_farmer: bool | None = None
    land_holding_acres: float | None = Field(default=None, ge=0.0)
    has_disability: bool | None = None
    is_bpl: bool | None = None


class EligibilityRuleOutcome(BaseModel):
    rule: str
    passed: bool | None
    message: str


class EligibilityCheckResponse(BaseModel):
    scheme_id: str
    evaluated_by: str = "deterministic_rule_engine_v1"
    preliminary_eligible: bool
    match_score: int
    checks: list[EligibilityRuleOutcome]
    missing_fields: list[str]
    disclaimer: str = (
        "Preliminary rule-based indication only — not an official government approval. "
        "Always verify final eligibility and deadlines on the official portal."
    )


class RecommendedSchemeItem(BaseModel):
    scheme: SchemeResponse
    match_score: int
    preliminary_eligible: bool
    match_reasons: list[str]


class RecommendationListResponse(BaseModel):
    items: list[RecommendedSchemeItem]
    disclaimer: str = (
        "Recommendations use non-AI deterministic filtering based on your profile and are "
        "not an official approval of eligibility."
    )


class SavedSchemeCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheme_id: str = Field(..., min_length=12, max_length=64)
    status: SavedStatus = "saved"
    notes: str | None = Field(default=None, max_length=500)


class SavedSchemeUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: SavedStatus | None = None
    notes: str | None = Field(default=None, max_length=500)


class SavedSchemeItem(BaseModel):
    id: str
    scheme_id: str
    status: SavedStatus
    notes: str | None = None
    created_at: datetime
    updated_at: datetime
    scheme: SchemeResponse


class SavedSchemeListResponse(BaseModel):
    items: list[SavedSchemeItem]
    total: int


class RecentlyViewedItem(BaseModel):
    viewed_at: datetime
    scheme: SchemeResponse


class RecentlyViewedListResponse(BaseModel):
    items: list[RecentlyViewedItem]
