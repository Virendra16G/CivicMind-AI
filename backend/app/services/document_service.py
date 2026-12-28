"""Secure PDF document upload, validation, private storage & text extraction (Phase 3)."""

import hashlib
import io
import logging
import math
import unicodedata
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError
from pypdf import PdfReader

from app.core.config import Settings
from app.database.indexes import DOCUMENTS_COLLECTION
from app.schemas.cms import (
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentVerifyRequest,
)
from app.services.audit_service import record_audit_log
from app.services.source_service import check_allowlist_status

logger = logging.getLogger("civicmind.documents")

PDF_MAGIC_BYTES = b"%PDF-"
ALLOWED_MIME_TYPES = {"application/pdf", "application/x-pdf"}


def _serialize_document(
    doc: dict[str, Any], *, include_full_text: bool = False
) -> DocumentResponse | DocumentDetailResponse:
    extracted = doc.get("extracted_text", "")
    preview = extracted[:400] if extracted else None
    base = dict(
        id=str(doc["_id"]),
        title=doc["title"],
        original_filename=doc["original_filename"],
        domain=doc["domain"],
        state_code=doc.get("state_code", "MH"),
        scheme_id=str(doc["scheme_id"]) if doc.get("scheme_id") else None,
        source_url=doc.get("source_url"),
        source_hostname=doc.get("source_hostname"),
        source_organization=doc["source_organization"],
        official_domain_status=doc.get("official_domain_status", "unlisted_domain"),
        publication_date=doc.get("publication_date"),
        retrieval_date=doc["retrieval_date"],
        last_verified_at=doc.get("last_verified_at"),
        reviewer_id=str(doc["reviewer_id"]) if doc.get("reviewer_id") else None,
        document_version=doc.get("document_version", "1.0"),
        content_hash=doc["content_hash"],
        file_size_bytes=doc["file_size_bytes"],
        mime_type=doc["mime_type"],
        page_count=doc.get("page_count", 0),
        char_count=doc.get("char_count", 0),
        processing_status=doc.get("processing_status", "pending"),
        processing_error=doc.get("processing_error"),
        verification_status=doc.get("verification_status", "pending_review"),
        extracted_text_preview=preview,
        uploaded_by=str(doc["uploaded_by"]),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )
    if include_full_text:
        return DocumentDetailResponse(**base, extracted_text=extracted)
    return DocumentResponse(**base)


def _extract_pdf_text(raw_bytes: bytes) -> tuple[str, int, str, str | None]:
    """Extract and NFC-normalize text from PDF bytes (CPU-friendly, ready for Phase 4 RAG)."""
    try:
        reader = PdfReader(io.BytesIO(raw_bytes))
        page_count = len(reader.pages)
        pages_text: list[str] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            cleaned = unicodedata.normalize("NFC", text).strip()
            if cleaned:
                pages_text.append(f"[Page {idx}]\n{cleaned}")

        combined = "\n\n".join(pages_text)
        if page_count > 0 and len(combined) < 20:
            return combined, page_count, "needs_ocr", None
        return combined, page_count, "extracted", None
    except Exception as exc:
        logger.warning("PDF text extraction failed: %s", exc)
        return "", 0, "failed", str(exc)


async def upload_pdf_document(
    db: AsyncDatabase,
    *,
    file: UploadFile,
    title: str,
    domain: str,
    state_code: str,
    source_organization: str,
    source_url: str | None,
    scheme_id: str | None,
    document_version: str,
    publication_date: datetime | None,
    actor: dict[str, Any],
    settings: Settings,
) -> DocumentResponse:
    """Validate, privately store, hash, and extract text from an uploaded PDF."""
    filename = Path(file.filename or "document.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf files are accepted.",
        )

    mime_type = (file.content_type or "").lower()
    if mime_type and mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file MIME type '{mime_type}'. Expected application/pdf.",
        )

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    raw_bytes = await file.read(max_bytes + 1)
    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    # Strict magic-bytes validation prevents renamed non-PDF files
    if not raw_bytes.startswith(PDF_MAGIC_BYTES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF header. File content is not a valid PDF document.",
        )

    content_hash = hashlib.sha256(raw_bytes).hexdigest()
    existing = await db[DOCUMENTS_COLLECTION].find_one({"content_hash": content_hash})
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An identical PDF document (matching SHA-256 hash) already exists.",
        )

    hostname: str | None = None
    domain_status = "unlisted_domain"
    if source_url:
        hostname, domain_status = await check_allowlist_status(db, source_url)

    # Save privately outside any public static directory using a safe UUID filename
    storage_root = Path(settings.upload_storage_dir).resolve() / domain
    storage_root.mkdir(parents=True, exist_ok=True)
    safe_filename = f"{uuid.uuid4().hex}.pdf"
    storage_path = storage_root / safe_filename
    storage_path.write_bytes(raw_bytes)

    extracted_text, page_count, proc_status, proc_error = _extract_pdf_text(raw_bytes)
    now = datetime.now(UTC)
    scheme_oid = ObjectId(scheme_id) if scheme_id and ObjectId.is_valid(scheme_id) else None

    doc = {
        "title": title.strip(),
        "original_filename": filename,
        "storage_path": str(storage_path),
        "domain": domain,
        "state_code": state_code.strip().upper(),
        "scheme_id": scheme_oid,
        "source_url": source_url,
        "source_hostname": hostname,
        "source_organization": source_organization.strip(),
        "official_domain_status": domain_status,
        "publication_date": publication_date,
        "retrieval_date": now,
        "last_verified_at": None,
        "reviewer_id": None,
        "document_version": document_version.strip(),
        "content_hash": content_hash,
        "file_size_bytes": len(raw_bytes),
        "mime_type": "application/pdf",
        "page_count": page_count,
        "char_count": len(extracted_text),
        "processing_status": proc_status,
        "processing_error": proc_error,
        "extracted_text": extracted_text,
        "verification_status": "pending_review",
        "uploaded_by": actor["_id"],
        "created_at": now,
        "updated_at": now,
    }

    try:
        res = await db[DOCUMENTS_COLLECTION].insert_one(doc)
    except DuplicateKeyError as exc:
        storage_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An identical PDF document already exists.",
        ) from exc

    doc["_id"] = res.inserted_id
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="document.uploaded",
        target_collection=DOCUMENTS_COLLECTION,
        target_id=res.inserted_id,
        reason="Uploaded official PDF document",
        changes_summary=(
            f"Uploaded '{filename}' ({len(raw_bytes)} bytes, "
            f"status={proc_status}, pages={page_count})"
        ),
    )
    return _serialize_document(doc)  # type: ignore[return-value]


async def list_documents(
    db: AsyncDatabase,
    *,
    domain: str | None = None,
    processing_status: str | None = None,
    verification_status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> DocumentListResponse:
    query: dict[str, Any] = {}
    if domain:
        query["domain"] = domain
    if processing_status:
        query["processing_status"] = processing_status
    if verification_status:
        query["verification_status"] = verification_status

    total = await db[DOCUMENTS_COLLECTION].count_documents(query)
    skip = (page - 1) * page_size
    docs = (
        await db[DOCUMENTS_COLLECTION]
        .find(query)
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(page_size)
        .to_list(length=page_size)
    )
    return DocumentListResponse(
        items=[_serialize_document(d) for d in docs],  # type: ignore[misc]
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


async def get_document_detail(db: AsyncDatabase, doc_id: str) -> DocumentDetailResponse:
    if not ObjectId.is_valid(doc_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    doc = await db[DOCUMENTS_COLLECTION].find_one({"_id": ObjectId(doc_id)})
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return _serialize_document(doc, include_full_text=True)  # type: ignore[return-value]


async def verify_document(
    db: AsyncDatabase,
    doc_id: str,
    payload: DocumentVerifyRequest,
    actor: dict[str, Any],
) -> DocumentResponse:
    if not ObjectId.is_valid(doc_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    oid = ObjectId(doc_id)
    existing = await db[DOCUMENTS_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    now = datetime.now(UTC)
    updates: dict[str, Any] = {
        "verification_status": payload.verification_status,
        "reviewer_id": actor["_id"],
        "updated_at": now,
    }
    if payload.verification_status == "verified":
        updates["last_verified_at"] = now

    await db[DOCUMENTS_COLLECTION].update_one({"_id": oid}, {"$set": updates})
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action=f"document.{payload.verification_status}",
        target_collection=DOCUMENTS_COLLECTION,
        target_id=oid,
        reason=payload.reason,
        changes_summary=f"Document '{existing['title']}' marked '{payload.verification_status}'",
    )
    updated = await db[DOCUMENTS_COLLECTION].find_one({"_id": oid})
    return _serialize_document(updated or existing)  # type: ignore[return-value]


async def delete_document(db: AsyncDatabase, doc_id: str, actor: dict[str, Any]) -> None:
    if not ObjectId.is_valid(doc_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    oid = ObjectId(doc_id)
    existing = await db[DOCUMENTS_COLLECTION].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    storage_path = existing.get("storage_path")
    if storage_path:
        Path(storage_path).unlink(missing_ok=True)

    await db[DOCUMENTS_COLLECTION].delete_one({"_id": oid})
    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="document.deleted",
        target_collection=DOCUMENTS_COLLECTION,
        target_id=oid,
        reason="Deleted private PDF document",
        changes_summary=f"Deleted document '{existing['title']}' ({existing['original_filename']})",
    )
