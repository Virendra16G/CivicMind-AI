"""Pydantic v2 schemas for Phase 3 Source Management, PDF Documents & Admin Overview."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.schemas.admin import AuditLogItem
from app.schemas.scheme import SchemeDomain

OfficialDomainStatus = Literal["allowlisted_official", "unlisted_domain"]
SourceVerificationStatus = Literal[
    "pending_review",
    "verified",
    "rejected",
    "needs_reverification",
    "expired",
]
DocumentProcessingStatus = Literal["pending", "extracted", "needs_ocr", "failed"]


class AllowlistEntryCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hostname: str = Field(..., min_length=4, max_length=180)
    organization_name: str = Field(..., min_length=2, max_length=200)
    jurisdiction: str = Field(default="MH", min_length=2, max_length=20)
    domains: list[SchemeDomain] = Field(default_factory=lambda: ["welfare"])
    notes: str = Field(default="", max_length=400)


class AllowlistEntryResponse(BaseModel):
    id: str
    hostname: str
    organization_name: str
    jurisdiction: str
    domains: list[str]
    trust_tier: str
    is_active: bool
    notes: str = ""
    last_verified_at: datetime | None = None
    created_at: datetime | None = None


class SourceCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_url: HttpUrl
    source_organization: str = Field(..., min_length=2, max_length=200)
    domain: SchemeDomain
    state_code: str = Field(default="MH", min_length=2, max_length=10)
    scheme_id: str | None = None
    publication_date: datetime | None = None
    document_version: str = Field(default="1.0", min_length=1, max_length=50)
    content_hash: str | None = Field(default=None, min_length=16, max_length=128)
    notes: str | None = Field(default=None, max_length=500)


class SourceVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verification_status: SourceVerificationStatus
    reason: str = Field(..., min_length=5, max_length=300)


class SourceResponse(BaseModel):
    id: str
    source_url: str
    source_hostname: str
    source_organization: str
    domain: SchemeDomain
    state_code: str
    scheme_id: str | None = None
    official_domain_status: OfficialDomainStatus
    publication_date: datetime | None = None
    retrieval_date: datetime
    last_verified_at: datetime | None = None
    reviewer_id: str | None = None
    document_version: str
    content_hash: str
    verification_status: SourceVerificationStatus
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class SourceListResponse(BaseModel):
    items: list[SourceResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DocumentVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verification_status: SourceVerificationStatus
    reason: str = Field(..., min_length=5, max_length=300)


class DocumentResponse(BaseModel):
    id: str
    title: str
    original_filename: str
    domain: SchemeDomain
    state_code: str
    scheme_id: str | None = None
    source_url: str | None = None
    source_hostname: str | None = None
    source_organization: str
    official_domain_status: OfficialDomainStatus
    publication_date: datetime | None = None
    retrieval_date: datetime
    last_verified_at: datetime | None = None
    reviewer_id: str | None = None
    document_version: str
    content_hash: str
    file_size_bytes: int
    mime_type: str
    page_count: int
    char_count: int
    processing_status: DocumentProcessingStatus
    processing_error: str | None = None
    verification_status: SourceVerificationStatus
    extracted_text_preview: str | None = None
    uploaded_by: str
    created_at: datetime
    updated_at: datetime


class DocumentDetailResponse(DocumentResponse):
    extracted_text: str = ""


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class AdminOverviewStats(BaseModel):
    total_schemes: int
    draft_schemes: int
    pending_reviews: int
    verified_schemes: int
    published_schemes: int
    expired_schemes: int
    rejected_schemes: int
    withdrawn_schemes: int
    needs_reverification_schemes: int
    sample_schemes: int
    total_users: int
    active_users: int
    content_managers: int
    admins: int
    total_sources: int
    verified_sources: int
    allowlisted_domains: int
    total_documents: int
    extracted_documents: int
    needs_ocr_documents: int
    verified_documents: int
    recent_audit_logs: list[AuditLogItem]
