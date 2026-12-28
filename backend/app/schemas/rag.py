"""Pydantic v2 schemas for Phase 4 RAG Chat, Sessions, Feedback & Document Ingestion."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.auth import SupportedLanguage
from app.schemas.scheme import SchemeDomain

GuidanceType = Literal[
    "verified_evidence",
    "preliminary_eligibility_plus_evidence",
    "abstained",
]
FeedbackRating = Literal["helpful", "not_helpful"]


class DocumentIngestResponse(BaseModel):
    document_id: str
    title: str
    document_version: str
    chunk_count: int
    detected_language: str
    embedding_dimensions: int
    indexed_at: datetime


class CitationItem(BaseModel):
    index: int
    document_id: str
    document_title: str
    source_url: str
    source_organization: str
    page_number: int
    document_version: str
    last_verified_at: datetime | None = None
    snippet: str
    is_verified_source: bool = True


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=2, max_length=1000)
    domain: SchemeDomain | None = None
    language: SupportedLanguage | None = None
    session_id: str | None = None
    scheme_id: str | None = None
    use_profile_context: bool = False


class ChatResponse(BaseModel):
    session_id: str
    message_id: str
    answer: str
    language: SupportedLanguage
    abstained: bool
    guidance_type: GuidanceType
    matched_scheme_title: str | None = None
    eligibility_disclaimer: str | None = None
    citations: list[CitationItem]
    top_vector_score: float
    latency_ms: int


class ChatSessionSummary(BaseModel):
    id: str
    title: str
    domain: str | None = None
    language: SupportedLanguage
    created_at: datetime
    updated_at: datetime


class ChatMessageItem(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    language: SupportedLanguage
    abstained: bool = False
    guidance_type: GuidanceType | None = None
    citations: list[CitationItem] = Field(default_factory=list)
    feedback: FeedbackRating | None = None
    created_at: datetime


class ChatSessionDetail(BaseModel):
    session: ChatSessionSummary
    messages: list[ChatMessageItem]


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: FeedbackRating
    comment: str | None = Field(default=None, max_length=400)


class SuggestedQuestion(BaseModel):
    domain: SchemeDomain
    en: str
    mr: str
