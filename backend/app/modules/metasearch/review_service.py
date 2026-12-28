"""Admin review queue for Metasearch results & controlled bridge into Phase 4 RAG."""

import hashlib
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.config import Settings
from app.database.indexes import (
    DOCUMENTS_COLLECTION,
    METASEARCH_QUEUE_COLLECTION,
)
from app.modules.metasearch.validator import canonicalize_url, classify_source_trust
from app.modules.rag.ingestion import detect_language, ingest_verified_document
from app.schemas.metasearch import (
    QueueApproveRequest,
    QueueRejectRequest,
    QueueSubmissionRequest,
    ReviewQueueItemResponse,
)
from app.services.audit_service import record_audit_log
from app.services.source_service import check_allowlist_status


def _serialize_queue_item(doc: dict[str, Any]) -> ReviewQueueItemResponse:
    return ReviewQueueItemResponse(
        id=str(doc["_id"]),
        title=doc["title"],
        url=doc["url"],
        canonical_url=doc["canonical_url"],
        hostname=doc["hostname"],
        snippet=doc["snippet"],
        domain=doc["domain"],
        state_code=doc.get("state_code", "MH"),
        source_organization=doc["source_organization"],
        published_date=doc.get("published_date"),
        detected_language=doc.get("detected_language", "en"),
        trust_tier=doc.get("trust_tier", "unverified_source"),
        is_duplicate_in_kb=bool(doc.get("is_duplicate_in_kb", False)),
        duplicate_document_id=(
            str(doc["duplicate_document_id"]) if doc.get("duplicate_document_id") else None
        ),
        review_status=doc.get("review_status", "pending_review"),
        review_reason=doc.get("review_reason"),
        ingested_document_id=(
            str(doc["ingested_document_id"]) if doc.get("ingested_document_id") else None
        ),
        ingested_chunk_count=doc.get("ingested_chunk_count"),
        submitted_by=str(doc["submitted_by"]),
        reviewed_by=str(doc["reviewed_by"]) if doc.get("reviewed_by") else None,
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def submit_to_review_queue(
    db: AsyncDatabase,
    *,
    payload: QueueSubmissionRequest,
    actor: dict[str, Any],
) -> ReviewQueueItemResponse:
    """Queue a discovered metasearch result for human Admin review (never auto-ingested)."""
    raw_url = str(payload.url)
    canonical, hostname = canonicalize_url(raw_url)
    if not canonical or not hostname:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or unsafe URL cannot be queued for review.",
        )

    trust_tier, _, _ = await classify_source_trust(
        db,
        canonical_url=canonical,
        hostname=hostname,
        title=payload.title,
        snippet=payload.snippet,
    )

    # Duplicate comparison against existing RAG documents collection
    existing_doc = await db[DOCUMENTS_COLLECTION].find_one(
        {"source_url": {"$in": [raw_url, canonical, canonical.rstrip("/")]}}
    )
    now = datetime.now(UTC)
    doc = {
        "title": payload.title.strip(),
        "url": raw_url,
        "canonical_url": canonical,
        "hostname": hostname,
        "snippet": payload.snippet.strip(),
        "domain": payload.domain,
        "state_code": payload.state_code.strip().upper(),
        "source_organization": payload.source_organization.strip(),
        "published_date": payload.published_date,
        "detected_language": detect_language(f"{payload.title} {payload.snippet}"),
        "trust_tier": trust_tier,
        "is_duplicate_in_kb": existing_doc is not None,
        "duplicate_document_id": existing_doc["_id"] if existing_doc else None,
        "review_status": "pending_review",
        "review_reason": None,
        "ingested_document_id": None,
        "ingested_chunk_count": None,
        "notes": payload.notes,
        "submitted_by": actor["_id"],
        "reviewed_by": None,
        "created_at": now,
        "updated_at": now,
    }

    try:
        res = await db[METASEARCH_QUEUE_COLLECTION].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This URL is already present in the metasearch review queue.",
        ) from exc

    doc["_id"] = res.inserted_id
    return _serialize_queue_item(doc)


async def list_review_queue(
    db: AsyncDatabase,
    *,
    review_status: str | None = None,
) -> list[ReviewQueueItemResponse]:
    query: dict[str, Any] = {}
    if review_status:
        query["review_status"] = review_status
    docs = (
        await db[METASEARCH_QUEUE_COLLECTION]
        .find(query)
        .sort("created_at", DESCENDING)
        .limit(100)
        .to_list(length=100)
    )
    return [_serialize_queue_item(d) for d in docs]


async def approve_and_ingest_queue_item(
    db: AsyncDatabase,
    *,
    item_id: str,
    payload: QueueApproveRequest,
    admin_user: dict[str, Any],
    settings: Settings,
) -> ReviewQueueItemResponse:
    """Admin verifies queued source, creates verified document, and triggers Phase 4 RAG ingest."""
    if not ObjectId.is_valid(item_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue item not found.")

    oid = ObjectId(item_id)
    item = await db[METASEARCH_QUEUE_COLLECTION].find_one({"_id": oid})
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue item not found.")

    now = datetime.now(UTC)
    hostname, allowlist_status = await check_allowlist_status(db, item["url"])
    content_hash = hashlib.sha256(
        f"{item['canonical_url']}|{payload.document_version}|{payload.verified_content}".encode()
    ).hexdigest()

    doc_res = await db[DOCUMENTS_COLLECTION].insert_one(
        {
            "title": item["title"],
            "original_filename": f"metasearch_{oid}.txt",
            "storage_path": "",
            "domain": item["domain"],
            "state_code": item.get("state_code", "MH"),
            "scheme_id": None,
            "source_url": item["canonical_url"],
            "source_hostname": hostname,
            "source_organization": payload.source_organization.strip(),
            "official_domain_status": allowlist_status,
            "publication_date": None,
            "retrieval_date": item["created_at"],
            "last_verified_at": now,
            "reviewer_id": admin_user["_id"],
            "document_version": payload.document_version.strip(),
            "content_hash": content_hash,
            "file_size_bytes": len(payload.verified_content.encode("utf-8")),
            "mime_type": "text/plain",
            "page_count": 1,
            "char_count": len(payload.verified_content),
            "processing_status": "extracted",
            "processing_error": None,
            "extracted_text": payload.verified_content.strip(),
            "verification_status": "verified",
            "uploaded_by": admin_user["_id"],
            "created_at": now,
            "updated_at": now,
        }
    )

    # Clean modular handoff to Phase 4 RAG ingestion pipeline
    ingest_res = await ingest_verified_document(
        db,
        doc_id=str(doc_res.inserted_id),
        actor=admin_user,
        settings=settings,
    )

    await db[METASEARCH_QUEUE_COLLECTION].update_one(
        {"_id": oid},
        {
            "$set": {
                "review_status": "approved_and_ingested",
                "review_reason": payload.reason.strip(),
                "trust_tier": "verified_official_source",
                "ingested_document_id": doc_res.inserted_id,
                "ingested_chunk_count": ingest_res["chunk_count"],
                "reviewed_by": admin_user["_id"],
                "updated_at": now,
            }
        },
    )

    await record_audit_log(
        db,
        actor_id=admin_user["_id"],
        actor_role=admin_user["role"],
        action="metasearch.approved_and_ingested",
        target_collection=METASEARCH_QUEUE_COLLECTION,
        target_id=oid,
        reason=payload.reason,
        changes_summary=(
            f"Approved '{item['canonical_url']}' and ingested "
            f"{ingest_res['chunk_count']} chunks into RAG"
        ),
    )

    updated = await db[METASEARCH_QUEUE_COLLECTION].find_one({"_id": oid})
    return _serialize_queue_item(updated or item)


async def reject_queue_item(
    db: AsyncDatabase,
    *,
    item_id: str,
    payload: QueueRejectRequest,
    admin_user: dict[str, Any],
) -> ReviewQueueItemResponse:
    """Admin rejects misleading, outdated, or unverified metasearch submission."""
    if not ObjectId.is_valid(item_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue item not found.")

    oid = ObjectId(item_id)
    item = await db[METASEARCH_QUEUE_COLLECTION].find_one({"_id": oid})
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue item not found.")

    now = datetime.now(UTC)
    await db[METASEARCH_QUEUE_COLLECTION].update_one(
        {"_id": oid},
        {
            "$set": {
                "review_status": "rejected",
                "review_reason": payload.reason.strip(),
                "reviewed_by": admin_user["_id"],
                "updated_at": now,
            }
        },
    )
    await record_audit_log(
        db,
        actor_id=admin_user["_id"],
        actor_role=admin_user["role"],
        action="metasearch.rejected",
        target_collection=METASEARCH_QUEUE_COLLECTION,
        target_id=oid,
        reason=payload.reason,
        changes_summary=f"Rejected queued URL '{item['canonical_url']}'",
    )
    updated = await db[METASEARCH_QUEUE_COLLECTION].find_one({"_id": oid})
    return _serialize_queue_item(updated or item)
