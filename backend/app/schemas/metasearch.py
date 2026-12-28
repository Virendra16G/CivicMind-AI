"""Pydantic v2 schemas for Phase 5 Independent Metasearch & Admin Review Queue."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.schemas.auth import SupportedLanguage
from app.schemas.scheme import SchemeDomain

TrustTier = Literal[
    "verified_official_source",
    "recognized_institutional_source",
    "general_information_source",
    "unverified_source",
]
ReviewQueueStatus = Literal[
    "pending_review",
    "approved_and_ingested",
    "rejected",
]


class MetasearchQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=2, max_length=300)
    domain: SchemeDomain | None = None
    language: SupportedLanguage | None = None
    max_results: int = Field(default=10, ge=1, le=25)
    bypass_cache: bool = False


class MetasearchResultItem(BaseModel):
    title: str
    url: str
    canonical_url: str
    resolved_url: str | None = None
    hostname: str
    snippet: str
    published_date: str | None = None
    detected_language: str
    trust_tier: TrustTier
    trust_label: str
    last_verified_at: datetime | None = None
    relevance_score: float
    found_by: list[str]
    redirect_warning: str | None = None


class MetasearchQueryResponse(BaseModel):
    query: str
    classified_domain: SchemeDomain
    classified_intent: str
    detected_language: str
    cached: bool
    providers_queried: list[str]
    provider_errors: list[str]
    official_and_institutional_results: list[MetasearchResultItem]
    general_and_unverified_results: list[MetasearchResultItem]
    disclaimer: str = (
        "Metasearch results are live web discoveries and are NOT automatically verified or "
        "ingested into the AI knowledge base. Only human-reviewed official sources enter RAG."
    )


class QueueSubmissionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=3, max_length=240)
    url: HttpUrl
    snippet: str = Field(..., min_length=5, max_length=2000)
    domain: SchemeDomain
    state_code: str = Field(default="MH", min_length=2, max_length=10)
    source_organization: str = Field(default="Pending Reviewer Identification", max_length=200)
    published_date: str | None = None
    notes: str | None = Field(default=None, max_length=500)


class QueueApproveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_organization: str = Field(..., min_length=2, max_length=200)
    document_version: str = Field(default="1.0", min_length=1, max_length=50)
    verified_content: str = Field(..., min_length=30, max_length=20000)
    reason: str = Field(..., min_length=5, max_length=300)


class QueueRejectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(..., min_length=5, max_length=300)


class ReviewQueueItemResponse(BaseModel):
    id: str
    title: str
    url: str
    canonical_url: str
    hostname: str
    snippet: str
    domain: SchemeDomain
    state_code: str
    source_organization: str
    published_date: str | None = None
    detected_language: str
    trust_tier: TrustTier
    is_duplicate_in_kb: bool
    duplicate_document_id: str | None = None
    review_status: ReviewQueueStatus
    review_reason: str | None = None
    ingested_document_id: str | None = None
    ingested_chunk_count: int | None = None
    submitted_by: str
    reviewed_by: str | None = None
    created_at: datetime
    updated_at: datetime
