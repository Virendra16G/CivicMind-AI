"""Official source management and allowlist verification service (Phase 3)."""

import hashlib
import math
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.database.indexes import SOURCE_REGISTRY_COLLECTION, SOURCES_COLLECTION
from app.schemas.cms import (
    AllowlistEntryCreateRequest,
    AllowlistEntryResponse,
    OfficialDomainStatus,
    SourceCreateRequest,
    SourceListResponse,
    SourceResponse,
    SourceVerifyRequest,
)
from app.services.audit_service import record_audit_log


def extract_hostname(url: str) -> str:
    parsed = urlparse(url)
    return (parsed.hostname or "").strip().lower()


async def check_allowlist_status(db: AsyncDatabase, url: str) -> tuple[str, OfficialDomainStatus]:
    """Check whether URL's exact hostname exists in active `source_registry`.

    IMPORTANT: A `.gov.in` suffix alone NEVER grants `allowlisted_official` status.
    Only exact active hostnames curated in `source_registry` qualify.
    """
    hostname = extract_hostname(url)
    if not hostname:
        return "", "unlisted_domain"

    match = await db[SOURCE_REGISTRY_COLLECTION].find_one(
        {"hostname": hostname, "is_active": True}
    )
    return hostname, ("allowlisted_official" if match is not None else "unlisted_domain")


def _serialize_allowlist(doc: dict[str, Any]) -> AllowlistEntryResponse:
    return AllowlistEntryResponse(
        id=str(doc["_id"]),
        hostname=doc["hostname"],
        organization_name=doc["organization_name"],
        jurisdiction=doc.get("jurisdiction", "MH"),
        domains=list(doc.get("domains", [])),
        trust_tier=doc.get("trust_tier", "tier_1_official"),
        is_active=bool(doc.get("is_active", True)),
        notes=doc.get("notes", ""),
        last_verified_at=doc.get("last_verified_at"),
        created_at=doc.get("created_at"),
    )


def _serialize_source(doc: dict[str, Any]) -> SourceResponse:
    return SourceResponse(
        id=str(doc["_id"]),
        source_url=doc["source_url"],
        source_hostname=doc["source_hostname"],
        source_organization=doc["source_organization"],
        domain=doc["domain"],
        state_code=doc.get("state_code", "MH"),
        scheme_id=str(doc["scheme_id"]) if doc.get("scheme_id") else None,
        official_domain_status=doc.get("official_domain_status", "unlisted_domain"),
        publication_date=doc.get("publication_date"),
        retrieval_date=doc["retrieval_date"],
        last_verified_at=doc.get("last_verified_at"),
        reviewer_id=str(doc["reviewer_id"]) if doc.get("reviewer_id") else None,
        document_version=doc.get("document_version", "1.0"),
        content_hash=doc["content_hash"],
        verification_status=doc.get("verification_status", "pending_review"),
        notes=doc.get("notes"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def list_allowlist(db: AsyncDatabase) -> list[AllowlistEntryResponse]:
    docs = (
        await db[SOURCE_REGISTRY_COLLECTION]
        .find({})
        .sort("hostname", ASCENDING)
        .to_list(length=200)
    )
    return [_serialize_allowlist(d) for d in docs]


async def add_allowlist_entry(
    db: AsyncDatabase, payload: AllowlistEntryCreateRequest, actor: dict[str, Any]
) -> AllowlistEntryResponse:
    hostname = payload.hostname.strip().lower()
    if "*" in hostname or "/" in hostname or " " in hostname:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Allowlist hostname must be an exact domain without wildcards or paths.",
        )

    now = datetime.now(UTC)
    doc = {
        "hostname": hostname,
        "organization_name": payload.organization_name.strip(),
        "jurisdiction": payload.jurisdiction.strip().upper(),
        "domains": list(payload.domains),
        "trust_tier": "tier_1_official",
        "is_active": True,
        "notes": payload.notes.strip(),
        "added_by": actor["_id"],
        "last_verified_at": now,
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = await db[SOURCE_REGISTRY_COLLECTION].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Hostname '{hostname}' is already in the allowlist.",
        ) from exc

    doc["_id"] = res.inserted_id
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="allowlist.added",
        target_collection=SOURCE_REGISTRY_COLLECTION,
        target_id=res.inserted_id,
        reason="Approved official government hostname added to allowlist",
        changes_summary=f"Added '{hostname}' ({payload.organization_name})",
    )
    return _serialize_allowlist(doc)


async def create_source_record(
    db: AsyncDatabase, payload: SourceCreateRequest, actor: dict[str, Any]
) -> SourceResponse:
    url_str = str(payload.source_url)
    hostname, domain_status = await check_allowlist_status(db, url_str)
    now = datetime.now(UTC)

    content_hash = (
        payload.content_hash
        or hashlib.sha256(f"{url_str}|{payload.document_version}".encode()).hexdigest()
    )
    scheme_oid = (
        ObjectId(payload.scheme_id)
        if payload.scheme_id and ObjectId.is_valid(payload.scheme_id)
        else None
    )

    doc = {
        "source_url": url_str,
        "source_hostname": hostname,
        "source_organization": payload.source_organization.strip(),
        "domain": payload.domain,
        "state_code": payload.state_code.strip().upper(),
        "scheme_id": scheme_oid,
        "official_domain_status": domain_status,
        "publication_date": payload.publication_date,
        "retrieval_date": now,
        "last_verified_at": None,
        "reviewer_id": None,
        "document_version": payload.document_version.strip(),
        "content_hash": content_hash,
        "verification_status": "pending_review",
        "notes": payload.notes.strip() if payload.notes else None,
        "submitted_by": actor["_id"],
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = await db[SOURCES_COLLECTION].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This source URL and document version already exist.",
        ) from exc

    doc["_id"] = res.inserted_id
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="source.created",
        target_collection=SOURCES_COLLECTION,
        target_id=res.inserted_id,
        reason="Registered official source record",
        changes_summary=f"Added source '{url_str}' (allowlist={domain_status})",
    )
    return _serialize_source(doc)


async def list_sources(
    db: AsyncDatabase,
    *,
    domain: str | None = None,
    verification_status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> SourceListResponse:
    query: dict[str, Any] = {}
    if domain:
        query["domain"] = domain
    if verification_status:
        query["verification_status"] = verification_status

    total = await db[SOURCES_COLLECTION].count_documents(query)
    skip = (page - 1) * page_size
    docs = (
        await db[SOURCES_COLLECTION]
        .find(query)
        .sort("updated_at", DESCENDING)
        .skip(skip)
        .limit(page_size)
        .to_list(length=page_size)
    )
    return SourceListResponse(
        items=[_serialize_source(d) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


async def verify_source_record(
    db: AsyncDatabase,
    source_id: str,
    payload: SourceVerifyRequest,
    actor: dict[str, Any],
) -> SourceResponse:
    if not ObjectId.is_valid(source_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found.")
    oid = ObjectId(source_id)
    existing = await db[SOURCES_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found.")

    now = datetime.now(UTC)
    updates: dict[str, Any] = {
        "verification_status": payload.verification_status,
        "reviewer_id": actor["_id"],
        "updated_at": now,
    }
    if payload.verification_status == "verified":
        updates["last_verified_at"] = now

    await db[SOURCES_COLLECTION].update_one({"_id": oid}, {"$set": updates})
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action=f"source.{payload.verification_status}",
        target_collection=SOURCES_COLLECTION,
        target_id=oid,
        reason=payload.reason,
        changes_summary=(
            f"Marked source '{existing['source_url']}' as '{payload.verification_status}'"
        ),
    )
    updated = await db[SOURCES_COLLECTION].find_one({"_id": oid})
    return _serialize_source(updated or existing)
