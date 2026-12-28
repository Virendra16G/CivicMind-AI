"""Service layer for scheme catalog, filtering, recommendations, saved & recently viewed."""

import math
import re
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.database.indexes import (
    CITIZEN_PROFILES_COLLECTION,
    RECENTLY_VIEWED_COLLECTION,
    SAVED_SCHEMES_COLLECTION,
    SCHEMES_COLLECTION,
)
from app.schemas.scheme import (
    BilingualList,
    BilingualText,
    EligibilityCheckInput,
    EligibilityCheckResponse,
    EligibilityRules,
    RecentlyViewedItem,
    RecentlyViewedListResponse,
    RecommendationListResponse,
    RecommendedSchemeItem,
    RequiredDocumentItem,
    SavedSchemeCreateRequest,
    SavedSchemeItem,
    SavedSchemeListResponse,
    SavedSchemeUpdateRequest,
    SchemeCreateRequest,
    SchemeListResponse,
    SchemeResponse,
    SchemeUpdateRequest,
)
from app.services.audit_service import record_audit_log
from app.services.eligibility_engine import evaluate_scheme_eligibility


def serialize_scheme(doc: dict[str, Any]) -> SchemeResponse:
    is_sample = bool(doc.get("is_sample_record", False))
    deadline = doc.get("deadline")
    is_rolling = bool(doc.get("is_rolling_deadline", False))
    is_expired = False
    if deadline is not None and not is_rolling:
        dl = deadline if deadline.tzinfo is not None else deadline.replace(tzinfo=UTC)
        is_expired = dl < datetime.now(UTC)

    return SchemeResponse(
        id=str(doc["_id"]),
        slug=doc["slug"],
        domain=doc["domain"],
        sub_category=doc["sub_category"],
        level=doc.get("level", "state"),
        state_code=doc.get("state_code", "MH"),
        is_sample_record=is_sample,
        department=BilingualText(**doc["department"]),
        title=BilingualText(**doc["title"]),
        summary=BilingualText(**doc["summary"]),
        benefits=BilingualList(**(doc.get("benefits") or {})),
        eligibility_rules=EligibilityRules(**(doc.get("eligibility_rules") or {})),
        required_documents=[
            RequiredDocumentItem(**d) for d in doc.get("required_documents", [])
        ],
        application_process=BilingualList(**(doc.get("application_process") or {})),
        important_dates=(
            BilingualText(**doc["important_dates"]) if doc.get("important_dates") else None
        ),
        official_url=str(doc["official_url"]),
        deadline=deadline,
        is_rolling_deadline=is_rolling,
        tags=list(doc.get("tags", [])),
        crop_categories=list(doc.get("crop_categories", [])),
        status=doc.get("status", "published"),
        data_origin="sample_development" if is_sample else "verified_official",
        is_expired=is_expired,
        source_name=doc.get("source_name"),
        source_verification_status=doc.get("source_verification_status", "draft"),
        last_verified_at=doc.get("last_verified_at"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def list_schemes(
    db: AsyncDatabase,
    *,
    domain: str | None = None,
    sub_category: str | None = None,
    state_code: str | None = None,
    category: str | None = None,
    education_level: str | None = None,
    max_income: int | None = None,
    farmer_only: bool | None = None,
    q: str | None = None,
    include_samples: bool = True,
    status_filter: str | None = None,
    sort_by: str = "updated_at",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 20,
    include_unverified: bool = False,
) -> SchemeListResponse:
    query: dict[str, Any] = {}
    if not include_unverified:
        query["status"] = "published"
    elif status_filter:
        query["status"] = status_filter
    if not include_samples:
        query["is_sample_record"] = False
    if domain:
        query["domain"] = domain
    if sub_category:
        query["sub_category"] = sub_category
    if state_code:
        upper_state = state_code.strip().upper()
        if upper_state != "ALL":
            query["state_code"] = {"$in": [upper_state, "CENTRAL"]}
    if category:
        query["eligibility_rules.categories"] = category
    if education_level:
        query["eligibility_rules.education_levels"] = education_level
    if max_income is not None:
        query["$or"] = [
            {"eligibility_rules.max_annual_income": None},
            {"eligibility_rules.max_annual_income": {"$gte": max_income}},
        ]
    if farmer_only is True:
        query["eligibility_rules.farmer_only"] = True
    if q and q.strip():
        pattern = re.escape(q.strip())
        search_clause = [
            {"title.en": {"$regex": pattern, "$options": "i"}},
            {"title.mr": {"$regex": pattern, "$options": "i"}},
            {"summary.en": {"$regex": pattern, "$options": "i"}},
            {"tags": {"$regex": pattern, "$options": "i"}},
            {"crop_categories": {"$regex": pattern, "$options": "i"}},
        ]
        if "$or" in query:
            existing_or = query.pop("$or")
            query["$and"] = [{"$or": existing_or}, {"$or": search_clause}]
        else:
            query["$or"] = search_clause

    sort_field_map = {
        "title": "title.en",
        "deadline": "deadline",
        "updated_at": "updated_at",
    }
    mongo_sort_field = sort_field_map.get(sort_by, "updated_at")
    direction = ASCENDING if sort_order == "asc" else DESCENDING

    total = await db[SCHEMES_COLLECTION].count_documents(query)
    skip = (page - 1) * page_size
    cursor = (
        db[SCHEMES_COLLECTION]
        .find(query)
        .sort(mongo_sort_field, direction)
        .skip(skip)
        .limit(page_size)
    )
    docs = await cursor.to_list(length=page_size)
    return SchemeListResponse(
        items=[serialize_scheme(d) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


async def get_scheme_by_slug_or_id(
    db: AsyncDatabase, slug_or_id: str, include_unverified: bool = False
) -> dict[str, Any]:
    if ObjectId.is_valid(slug_or_id):
        query: dict[str, Any] = {"_id": ObjectId(slug_or_id)}
    else:
        query = {"slug": slug_or_id}

    if not include_unverified:
        query["status"] = "published"

    doc = await db[SCHEMES_COLLECTION].find_one(query)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme not found.",
        )
    return doc


async def create_scheme(
    db: AsyncDatabase, payload: SchemeCreateRequest, actor: dict[str, Any]
) -> SchemeResponse:
    if actor["role"] != "admin" and payload.status in {
        "verified",
        "published",
        "rejected",
        "expired",
        "withdrawn",
        "archived",
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can verify, publish, reject, or archive schemes.",
        )

    now = datetime.now(UTC)
    doc = payload.model_dump(mode="json")
    doc["deadline"] = payload.deadline
    doc["source_document_ids"] = []
    doc["last_verified_at"] = (
        now if payload.status == "published" and not payload.is_sample_record else None
    )
    doc["created_by"] = actor["_id"]
    doc["created_at"] = now
    doc["updated_at"] = now

    try:
        res = await db[SCHEMES_COLLECTION].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A scheme with this slug already exists.",
        ) from exc

    doc["_id"] = res.inserted_id
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="scheme.created",
        target_collection=SCHEMES_COLLECTION,
        target_id=res.inserted_id,
        reason="Scheme created via API",
        changes_summary=(
            f"Created scheme '{payload.slug}' ({payload.domain}, status={payload.status})"
        ),
    )
    return serialize_scheme(doc)


async def update_scheme(
    db: AsyncDatabase,
    scheme_id: str,
    payload: SchemeUpdateRequest,
    actor: dict[str, Any],
) -> SchemeResponse:
    if not ObjectId.is_valid(scheme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    oid = ObjectId(scheme_id)
    existing = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    if actor["role"] != "admin" and payload.status in {
        "verified",
        "published",
        "rejected",
        "expired",
        "withdrawn",
        "archived",
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can verify, publish, reject, or archive schemes.",
        )

    updates = payload.model_dump(mode="json", exclude_none=True)
    if payload.deadline is not None:
        updates["deadline"] = payload.deadline
    now = datetime.now(UTC)
    updates["updated_at"] = now
    if payload.status == "published" and not existing.get("is_sample_record", False):
        updates["last_verified_at"] = now

    await db[SCHEMES_COLLECTION].update_one({"_id": oid}, {"$set": updates})
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="scheme.updated",
        target_collection=SCHEMES_COLLECTION,
        target_id=oid,
        reason="Scheme updated via API",
        changes_summary=f"Updated fields {sorted(updates.keys())} on '{existing['slug']}'",
    )
    updated = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    return serialize_scheme(updated or existing)


async def submit_scheme_for_review(
    db: AsyncDatabase, scheme_id: str, reason: str, actor: dict[str, Any]
) -> SchemeResponse:
    if not ObjectId.is_valid(scheme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    oid = ObjectId(scheme_id)
    existing = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    now = datetime.now(UTC)
    await db[SCHEMES_COLLECTION].update_one(
        {"_id": oid},
        {"$set": {"status": "pending_review", "updated_at": now}},
    )
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="scheme.submitted_for_review",
        target_collection=SCHEMES_COLLECTION,
        target_id=oid,
        reason=reason,
        changes_summary=f"Submitted '{existing['slug']}' for admin approval",
    )
    updated = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    return serialize_scheme(updated or existing)


async def verify_scheme(
    db: AsyncDatabase, scheme_id: str, reason: str, actor: dict[str, Any]
) -> SchemeResponse:
    """Admin reviewer verifies scheme content (Pending Review -> Verified)."""
    if not ObjectId.is_valid(scheme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    oid = ObjectId(scheme_id)
    existing = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    now = datetime.now(UTC)
    await db[SCHEMES_COLLECTION].update_one(
        {"_id": oid},
        {
            "$set": {
                "status": "verified",
                "source_verification_status": "verified",
                "verified_by": actor["_id"],
                "last_verified_at": now,
                "updated_at": now,
            }
        },
    )
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="scheme.verified",
        target_collection=SCHEMES_COLLECTION,
        target_id=oid,
        reason=reason,
        changes_summary=f"Verified scheme '{existing['slug']}' prior to publication",
    )
    updated = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    return serialize_scheme(updated or existing)


async def reject_scheme(
    db: AsyncDatabase, scheme_id: str, reason: str, actor: dict[str, Any]
) -> SchemeResponse:
    """Admin reviewer rejects scheme submission back to Content Manager."""
    if not ObjectId.is_valid(scheme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    oid = ObjectId(scheme_id)
    existing = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    now = datetime.now(UTC)
    await db[SCHEMES_COLLECTION].update_one(
        {"_id": oid},
        {
            "$set": {
                "status": "rejected",
                "source_verification_status": "rejected",
                "updated_at": now,
            }
        },
    )
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="scheme.rejected",
        target_collection=SCHEMES_COLLECTION,
        target_id=oid,
        reason=reason,
        changes_summary=f"Rejected scheme '{existing['slug']}'",
    )
    updated = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    return serialize_scheme(updated or existing)


async def mark_scheme_status(
    db: AsyncDatabase,
    scheme_id: str,
    new_status: str,
    reason: str,
    actor: dict[str, Any],
) -> SchemeResponse:
    """Admin marks a scheme as expired, withdrawn, needs_reverification, or archived."""
    if not ObjectId.is_valid(scheme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    oid = ObjectId(scheme_id)
    existing = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    now = datetime.now(UTC)
    await db[SCHEMES_COLLECTION].update_one(
        {"_id": oid},
        {
            "$set": {
                "status": new_status,
                "source_verification_status": new_status,
                "updated_at": now,
            }
        },
    )
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action=f"scheme.{new_status}",
        target_collection=SCHEMES_COLLECTION,
        target_id=oid,
        reason=reason,
        changes_summary=f"Marked scheme '{existing['slug']}' as '{new_status}'",
    )
    updated = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    return serialize_scheme(updated or existing)


async def publish_scheme(
    db: AsyncDatabase, scheme_id: str, reason: str, actor: dict[str, Any]
) -> SchemeResponse:
    if not ObjectId.is_valid(scheme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    oid = ObjectId(scheme_id)
    existing = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    now = datetime.now(UTC)
    await db[SCHEMES_COLLECTION].update_one(
        {"_id": oid},
        {
            "$set": {
                "status": "published",
                "source_verification_status": "verified",
                "verified_by": actor["_id"],
                "last_verified_at": now,
                "updated_at": now,
            }
        },
    )
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="scheme.published",
        target_collection=SCHEMES_COLLECTION,
        target_id=oid,
        reason=reason,
        changes_summary=f"Approved and published scheme '{existing['slug']}'",
    )
    updated = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    return serialize_scheme(updated or existing)


async def archive_scheme(
    db: AsyncDatabase, scheme_id: str, reason: str, actor: dict[str, Any]
) -> SchemeResponse:
    if not ObjectId.is_valid(scheme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    oid = ObjectId(scheme_id)
    existing = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    now = datetime.now(UTC)
    await db[SCHEMES_COLLECTION].update_one(
        {"_id": oid},
        {
            "$set": {
                "status": "archived",
                "source_verification_status": "archived",
                "updated_at": now,
            }
        },
    )
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="scheme.archived",
        target_collection=SCHEMES_COLLECTION,
        target_id=oid,
        reason=reason,
        changes_summary=f"Archived scheme '{existing['slug']}'",
    )
    updated = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    return serialize_scheme(updated or existing)


async def delete_scheme(
    db: AsyncDatabase, scheme_id: str, actor: dict[str, Any]
) -> None:
    if not ObjectId.is_valid(scheme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    oid = ObjectId(scheme_id)
    existing = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    await db[SCHEMES_COLLECTION].delete_one({"_id": oid})
    await db[SAVED_SCHEMES_COLLECTION].delete_many({"scheme_id": oid})
    await db[RECENTLY_VIEWED_COLLECTION].delete_many({"scheme_id": oid})
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="scheme.deleted",
        target_collection=SCHEMES_COLLECTION,
        target_id=oid,
        reason="Scheme deleted via API",
        changes_summary=f"Deleted scheme '{existing['slug']}'",
    )


async def check_scheme_eligibility(
    db: AsyncDatabase,
    scheme_id: str,
    user_doc: dict[str, Any] | None,
    ad_hoc: EligibilityCheckInput | None,
) -> EligibilityCheckResponse:
    scheme_doc = await get_scheme_by_slug_or_id(db, scheme_id)
    attributes: dict[str, Any] = {}

    if user_doc is not None:
        profile = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]})
        if profile:
            attributes.update(profile)

    if ad_hoc is not None:
        for k, v in ad_hoc.model_dump(exclude_none=True).items():
            attributes[k] = v

    return evaluate_scheme_eligibility(scheme_doc, attributes)


async def get_recommended_schemes(
    db: AsyncDatabase, user_doc: dict[str, Any], limit: int = 6
) -> RecommendationListResponse:
    """Non-AI deterministic filtering & ranking based on the citizen's saved profile."""
    profile = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]}) or {}
    if "state_code" not in profile:
        profile["state_code"] = "MH"

    docs = await db[SCHEMES_COLLECTION].find({"status": "published"}).to_list(length=100)

    scored: list[RecommendedSchemeItem] = []
    for doc in docs:
        result = evaluate_scheme_eligibility(doc, profile)
        failed = any(c.passed is False for c in result.checks)
        if failed:
            continue
        reasons = [c.message for c in result.checks if c.passed is True][:3]
        if not reasons:
            reasons = [f"Available in {doc.get('state_code', 'MH')}."]
        scored.append(
            RecommendedSchemeItem(
                scheme=serialize_scheme(doc),
                match_score=result.match_score,
                preliminary_eligible=result.preliminary_eligible,
                match_reasons=reasons,
            )
        )

    scored.sort(key=lambda item: (item.preliminary_eligible, item.match_score), reverse=True)
    return RecommendationListResponse(items=scored[:limit])


# ==================== SAVED SCHEMES ====================


async def list_saved_schemes(
    db: AsyncDatabase, user_doc: dict[str, Any]
) -> SavedSchemeListResponse:
    saved_docs = (
        await db[SAVED_SCHEMES_COLLECTION]
        .find({"user_id": user_doc["_id"]})
        .sort("updated_at", DESCENDING)
        .to_list(length=100)
    )
    items: list[SavedSchemeItem] = []
    for sdoc in saved_docs:
        scheme = await db[SCHEMES_COLLECTION].find_one({"_id": sdoc["scheme_id"]})
        if scheme is None:
            continue
        items.append(
            SavedSchemeItem(
                id=str(sdoc["_id"]),
                scheme_id=str(sdoc["scheme_id"]),
                status=sdoc.get("status", "saved"),
                notes=sdoc.get("notes"),
                created_at=sdoc["created_at"],
                updated_at=sdoc["updated_at"],
                scheme=serialize_scheme(scheme),
            )
        )
    return SavedSchemeListResponse(items=items, total=len(items))


async def save_scheme(
    db: AsyncDatabase, user_doc: dict[str, Any], payload: SavedSchemeCreateRequest
) -> SavedSchemeItem:
    scheme_doc = await get_scheme_by_slug_or_id(db, payload.scheme_id)
    now = datetime.now(UTC)
    await db[SAVED_SCHEMES_COLLECTION].update_one(
        {"user_id": user_doc["_id"], "scheme_id": scheme_doc["_id"]},
        {
            "$set": {
                "status": payload.status,
                "notes": payload.notes,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )
    sdoc = await db[SAVED_SCHEMES_COLLECTION].find_one(
        {"user_id": user_doc["_id"], "scheme_id": scheme_doc["_id"]}
    )
    assert sdoc is not None
    return SavedSchemeItem(
        id=str(sdoc["_id"]),
        scheme_id=str(scheme_doc["_id"]),
        status=sdoc["status"],
        notes=sdoc.get("notes"),
        created_at=sdoc["created_at"],
        updated_at=sdoc["updated_at"],
        scheme=serialize_scheme(scheme_doc),
    )


async def update_saved_scheme(
    db: AsyncDatabase,
    user_doc: dict[str, Any],
    scheme_id: str,
    payload: SavedSchemeUpdateRequest,
) -> SavedSchemeItem:
    if not ObjectId.is_valid(scheme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved scheme not found.")
    oid = ObjectId(scheme_id)
    existing = await db[SAVED_SCHEMES_COLLECTION].find_one(
        {"user_id": user_doc["_id"], "scheme_id": oid}
    )
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved scheme not found.")

    updates: dict[str, Any] = {"updated_at": datetime.now(UTC)}
    if payload.status is not None:
        updates["status"] = payload.status
    if payload.notes is not None:
        updates["notes"] = payload.notes

    await db[SAVED_SCHEMES_COLLECTION].update_one({"_id": existing["_id"]}, {"$set": updates})
    updated = await db[SAVED_SCHEMES_COLLECTION].find_one({"_id": existing["_id"]})
    scheme_doc = await db[SCHEMES_COLLECTION].find_one({"_id": oid})
    assert updated is not None and scheme_doc is not None
    return SavedSchemeItem(
        id=str(updated["_id"]),
        scheme_id=str(oid),
        status=updated["status"],
        notes=updated.get("notes"),
        created_at=updated["created_at"],
        updated_at=updated["updated_at"],
        scheme=serialize_scheme(scheme_doc),
    )


async def remove_saved_scheme(
    db: AsyncDatabase, user_doc: dict[str, Any], scheme_id: str
) -> None:
    if not ObjectId.is_valid(scheme_id):
        return
    await db[SAVED_SCHEMES_COLLECTION].delete_one(
        {"user_id": user_doc["_id"], "scheme_id": ObjectId(scheme_id)}
    )


# ==================== RECENTLY VIEWED ====================


async def record_recently_viewed(
    db: AsyncDatabase, user_doc: dict[str, Any], scheme_id: str
) -> None:
    scheme_doc = await get_scheme_by_slug_or_id(db, scheme_id)
    await db[RECENTLY_VIEWED_COLLECTION].update_one(
        {"user_id": user_doc["_id"], "scheme_id": scheme_doc["_id"]},
        {"$set": {"viewed_at": datetime.now(UTC)}},
        upsert=True,
    )


async def list_recently_viewed(
    db: AsyncDatabase, user_doc: dict[str, Any], limit: int = 6
) -> RecentlyViewedListResponse:
    docs = (
        await db[RECENTLY_VIEWED_COLLECTION]
        .find({"user_id": user_doc["_id"]})
        .sort("viewed_at", DESCENDING)
        .limit(limit)
        .to_list(length=limit)
    )
    items: list[RecentlyViewedItem] = []
    for rdoc in docs:
        scheme = await db[SCHEMES_COLLECTION].find_one({"_id": rdoc["scheme_id"]})
        if scheme is None:
            continue
        items.append(
            RecentlyViewedItem(
                viewed_at=rdoc["viewed_at"],
                scheme=serialize_scheme(scheme),
            )
        )
    return RecentlyViewedListResponse(items=items)
