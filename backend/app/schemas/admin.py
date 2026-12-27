"""Pydantic v2 schemas for admin user management, RBAC, and audit logs."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.auth import SupportedLanguage, UserRole


class AdminUserItem(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    preferred_language: SupportedLanguage
    is_active: bool
    is_verified: bool
    created_at: datetime
    last_login_at: datetime | None = None


class AdminUserListResponse(BaseModel):
    items: list[AdminUserItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class RoleUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: UserRole
    reason: str = Field(..., min_length=5, max_length=300)


class StatusUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool
    reason: str = Field(..., min_length=5, max_length=300)


class AuditLogItem(BaseModel):
    id: str
    actor_id: str
    actor_role: str
    action: str
    target_collection: str
    target_id: str
    reason: str
    changes_summary: str
    created_at: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogItem]
    total: int
    page: int
    page_size: int
    total_pages: int
