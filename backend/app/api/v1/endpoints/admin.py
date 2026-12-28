"""Admin-only user management, role promotion/demotion, and audit log endpoints."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.api.deps import require_roles
from app.database.mongodb import mongodb_manager
from app.schemas.admin import (
    AdminUserItem,
    AdminUserListResponse,
    AuditLogListResponse,
    RoleUpdateRequest,
    StatusUpdateRequest,
)
from app.schemas.cms import AdminOverviewStats
from app.services.admin_service import (
    get_admin_overview_stats,
    list_audit_logs,
    list_users,
    update_user_role,
    update_user_status,
)

router = APIRouter(prefix="/admin", tags=["Administration (RBAC)"])
AdminDep = Annotated[dict[str, Any], Depends(require_roles("admin"))]


@router.get("/overview", response_model=AdminOverviewStats)
async def admin_overview(_admin: AdminDep) -> AdminOverviewStats:
    db = mongodb_manager.get_database()
    return await get_admin_overview_stats(db)


@router.get("/users", response_model=AdminUserListResponse)
async def get_users(
    _admin: AdminDep,
    role: str | None = Query(default=None),
    q: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> AdminUserListResponse:
    db = mongodb_manager.get_database()
    return await list_users(db, role=role, q=q, page=page, page_size=page_size)


@router.patch("/users/{user_id}/role", response_model=AdminUserItem)
async def patch_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    admin_user: AdminDep,
) -> AdminUserItem:
    db = mongodb_manager.get_database()
    return await update_user_role(
        db,
        actor=admin_user,
        target_user_id=user_id,
        new_role=payload.role,
        reason=payload.reason,
    )


@router.patch("/users/{user_id}/status", response_model=AdminUserItem)
async def patch_user_status(
    user_id: str,
    payload: StatusUpdateRequest,
    admin_user: AdminDep,
) -> AdminUserItem:
    db = mongodb_manager.get_database()
    return await update_user_status(
        db,
        actor=admin_user,
        target_user_id=user_id,
        is_active=payload.is_active,
        reason=payload.reason,
    )


@router.get("/audit-logs", response_model=AuditLogListResponse)
async def get_audit_logs(
    _admin: AdminDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> AuditLogListResponse:
    db = mongodb_manager.get_database()
    return await list_audit_logs(db, page=page, page_size=page_size)
