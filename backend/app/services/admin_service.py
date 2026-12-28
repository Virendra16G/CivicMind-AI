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
    DOCUMENTS_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    SCHEMES_COLLECTION,
    SOURCE_REGISTRY_COLLECTION,
    SOURCES_COLLECTION,
    USERS_COLLECTION,
)
from app.schemas.admin import (
    AdminUserItem,
    AdminUserListResponse,
    AuditLogItem,
    AuditLogListResponse,
)
from app.schemas.cms import AdminOverviewStats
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


async def get_admin_overview_stats(db: AsyncDatabase) -> AdminOverviewStats:
    """Aggregate live platform KPIs for the Phase 3 Admin Dashboard."""
    now = datetime.now(UTC)
    schemes = db[SCHEMES_COLLECTION]
    users = db[USERS_COLLECTION]
    sources = db[SOURCES_COLLECTION]
    docs = db[DOCUMENTS_COLLECTION]

    total_schemes = await schemes.count_documents({})
    draft_schemes = await schemes.count_documents({"status": "draft"})
    pending_reviews = await schemes.count_documents({"status": "pending_review"})
    verified_schemes = await schemes.count_documents({"status": "verified"})
    published_schemes = await schemes.count_documents({"status": "published"})
    expired_schemes = await schemes.count_documents(
        {
            "$or": [
                {"status": "expired"},
                {"is_rolling_deadline": False, "deadline": {"$lt": now}},
            ]
        }
    )
    rejected_schemes = await schemes.count_documents({"status": "rejected"})
    withdrawn_schemes = await schemes.count_documents({"status": "withdrawn"})
    needs_reverification_schemes = await schemes.count_documents(
        {"status": "needs_reverification"}
    )
    sample_schemes = await schemes.count_documents({"is_sample_record": True})

    total_users = await users.count_documents({})
    active_users = await users.count_documents({"is_active": True})
    content_managers = await users.count_documents({"role": "content_manager"})
    admins = await users.count_documents({"role": "admin"})

    total_sources = await sources.count_documents({})
    verified_sources = await sources.count_documents({"verification_status": "verified"})
    allowlisted_domains = await db[SOURCE_REGISTRY_COLLECTION].count_documents(
        {"is_active": True}
    )

    total_documents = await docs.count_documents({})
    extracted_documents = await docs.count_documents({"processing_status": "extracted"})
    needs_ocr_documents = await docs.count_documents({"processing_status": "needs_ocr"})
    verified_documents = await docs.count_documents({"verification_status": "verified"})

    recent_logs = await list_audit_logs(db, page=1, page_size=10)

    return AdminOverviewStats(
        total_schemes=total_schemes,
        draft_schemes=draft_schemes,
        pending_reviews=pending_reviews,
        verified_schemes=verified_schemes,
        published_schemes=published_schemes,
        expired_schemes=expired_schemes,
        rejected_schemes=rejected_schemes,
        withdrawn_schemes=withdrawn_schemes,
        needs_reverification_schemes=needs_reverification_schemes,
        sample_schemes=sample_schemes,
        total_users=total_users,
        active_users=active_users,
        content_managers=content_managers,
        admins=admins,
        total_sources=total_sources,
        verified_sources=verified_sources,
        allowlisted_domains=allowlisted_domains,
        total_documents=total_documents,
        extracted_documents=extracted_documents,
        needs_ocr_documents=needs_ocr_documents,
        verified_documents=verified_documents,
        recent_audit_logs=recent_logs.items,
    )
