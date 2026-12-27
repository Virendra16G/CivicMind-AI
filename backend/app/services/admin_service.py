"""Admin user management, RBAC promotion/demotion, and audit log service."""

import math
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.database.indexes import (
    AUDIT_LOGS_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    USERS_COLLECTION,
)
from app.schemas.admin import (
    AdminUserItem,
    AdminUserListResponse,
    AuditLogItem,
    AuditLogListResponse,
)
from app.services.audit_service import record_audit_log


def _serialize_admin_user(doc: dict[str, Any]) -> AdminUserItem:
    return AdminUserItem(
        id=str(doc["_id"]),
        email=doc["email"],
        full_name=doc["full_name"],
        role=doc["role"],
        preferred_language=doc.get("preferred_language", "en"),
        is_active=doc.get("is_active", True),
        is_verified=doc.get("is_verified", False),
        created_at=doc["created_at"],
        last_login_at=doc.get("last_login_at"),
    )


async def list_users(
    db: AsyncDatabase,
    *,
    role: str | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> AdminUserListResponse:
    query: dict[str, Any] = {}
    if role:
        query["role"] = role
    if q and q.strip():
        escaped = q.strip()
        query["$or"] = [
            {"email": {"$regex": escaped, "$options": "i"}},
            {"full_name": {"$regex": escaped, "$options": "i"}},
        ]

    total = await db[USERS_COLLECTION].count_documents(query)
    skip = (page - 1) * page_size
    cursor = (
        db[USERS_COLLECTION]
        .find(query)
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(page_size)
    )
    docs = await cursor.to_list(length=page_size)
    return AdminUserListResponse(
        items=[_serialize_admin_user(d) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


async def update_user_role(
    db: AsyncDatabase,
    *,
    actor: dict[str, Any],
    target_user_id: str,
    new_role: str,
    reason: str,
) -> AdminUserItem:
    if not ObjectId.is_valid(target_user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    target = await db[USERS_COLLECTION].find_one({"_id": ObjectId(target_user_id)})
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    old_role = target["role"]
    if old_role == "admin" and new_role != "admin":
        active_admins = await db[USERS_COLLECTION].count_documents(
            {"role": "admin", "is_active": True}
        )
        if active_admins <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot demote the last active administrator.",
            )

    now = datetime.now(UTC)
    await db[USERS_COLLECTION].update_one(
        {"_id": target["_id"]},
        {"$set": {"role": new_role, "updated_at": now}},
    )

    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="user.role_updated",
        target_collection=USERS_COLLECTION,
        target_id=target["_id"],
        reason=reason,
        changes_summary=f"Role changed from '{old_role}' to '{new_role}' for {target['email']}",
    )

    updated = await db[USERS_COLLECTION].find_one({"_id": target["_id"]})
    return _serialize_admin_user(updated or target)


async def update_user_status(
    db: AsyncDatabase,
    *,
    actor: dict[str, Any],
    target_user_id: str,
    is_active: bool,
    reason: str,
) -> AdminUserItem:
    if not ObjectId.is_valid(target_user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    target = await db[USERS_COLLECTION].find_one({"_id": ObjectId(target_user_id)})
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if target["role"] == "admin" and not is_active:
        active_admins = await db[USERS_COLLECTION].count_documents(
            {"role": "admin", "is_active": True}
        )
        if active_admins <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot suspend the last active administrator.",
            )

    now = datetime.now(UTC)
    await db[USERS_COLLECTION].update_one(
        {"_id": target["_id"]},
        {"$set": {"is_active": is_active, "updated_at": now}},
    )
    if not is_active:
        await db[REFRESH_TOKENS_COLLECTION].update_many(
            {"user_id": target["_id"]},
            {"$set": {"revoked": True}},
        )

    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="user.status_updated",
        target_collection=USERS_COLLECTION,
        target_id=target["_id"],
        reason=reason,
        changes_summary=(
            f"Account {'activated' if is_active else 'suspended'} for {target['email']}"
        ),
    )

    updated = await db[USERS_COLLECTION].find_one({"_id": target["_id"]})
    return _serialize_admin_user(updated or target)


async def list_audit_logs(
    db: AsyncDatabase, *, page: int = 1, page_size: int = 20
) -> AuditLogListResponse:
    total = await db[AUDIT_LOGS_COLLECTION].count_documents({})
    skip = (page - 1) * page_size
    cursor = (
        db[AUDIT_LOGS_COLLECTION]
        .find({})
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(page_size)
    )
    docs = await cursor.to_list(length=page_size)
    items = [
        AuditLogItem(
            id=str(d["_id"]),
            actor_id=str(d["actor_id"]),
            actor_role=d["actor_role"],
            action=d["action"],
            target_collection=d["target_collection"],
            target_id=str(d["target_id"]),
            reason=d["reason"],
            changes_summary=d["changes_summary"],
            created_at=d["created_at"],
        )
        for d in docs
    ]
    return AuditLogListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )
