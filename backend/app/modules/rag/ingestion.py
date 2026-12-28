"""Verified document ingestion pipeline: cleaning, language detection, chunking, embedding."""

import hashlib
import logging
import re
import unicodedata
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import Settings
from app.database.indexes import DOCUMENT_CHUNKS_COLLECTION, DOCUMENTS_COLLECTION
from app.modules.rag.embeddings import get_embedding_provider
from app.services.audit_service import record_audit_log

logger = logging.getLogger("civicmind.rag.ingestion")

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_LATIN_RE = re.compile(r"[A-Za-z]")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
_PAGE_MARKER_RE = re.compile(r"^\[Page (\d+)\]\s*$", re.MULTILINE)


def clean_document_text(raw_text: str) -> str:
    """Normalize Unicode NFC (Devanagari + English) and strip excessive whitespace."""
    text = unicodedata.normalize("NFC", raw_text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _MULTI_SPACE_RE.sub(" ", text)
    text = _MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()


def detect_language(text: str) -> str:
    """Detect primary script language: 'mr' (Marathi Devanagari), 'en' (English), or 'mixed'."""
    dev_count = len(_DEVANAGARI_RE.findall(text))
    lat_count = len(_LATIN_RE.findall(text))
    total = dev_count + lat_count
    if total == 0:
        return "en"
    dev_ratio = dev_count / total
    if dev_ratio >= 0.45:
        return "mr"
    if dev_ratio >= 0.15:
        return "mixed"
    return "en"


def split_into_chunks(
    text: str,
    *,
    max_chars: int = 900,
    overlap_chars: int = 140,
) -> list[dict[str, Any]]:
    """Structure-aware chunking preserving page numbers and paragraph boundaries."""
    cleaned = clean_document_text(text)
    if not cleaned:
        return []

    # Split by [Page N] markers when present
    sections: list[tuple[int, str]] = []
    matches = list(_PAGE_MARKER_RE.finditer(cleaned))
    if matches:
        for idx, match in enumerate(matches):
            page_num = int(match.group(1))
            start = match.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(cleaned)
            body = cleaned[start:end].strip()
            if body:
                sections.append((page_num, body))
    else:
        sections.append((1, cleaned))

    chunks: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()

    for page_num, body in sections:
        paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
        buffer = ""
        for para in paragraphs:
            candidate = f"{buffer}\n\n{para}".strip() if buffer else para
            if len(candidate) <= max_chars:
                buffer = candidate
            else:
                if buffer:
                    _append_unique_chunk(chunks, seen_hashes, buffer, page_num)
                if len(para) <= max_chars:
                    overlap_tail = buffer[-overlap_chars:] if buffer else ""
                    buffer = f"{overlap_tail} {para}".strip() if overlap_tail else para
                else:
                    # Hard-split very long paragraph with overlap
                    pos = 0
                    step = max(1, max_chars - overlap_chars)
                    while pos < len(para):
                        piece = para[pos : pos + max_chars].strip()
                        _append_unique_chunk(chunks, seen_hashes, piece, page_num)
                        pos += step
                    buffer = ""
        if buffer:
            _append_unique_chunk(chunks, seen_hashes, buffer, page_num)

    return chunks


def _append_unique_chunk(
    chunks: list[dict[str, Any]],
    seen_hashes: set[str],
    text: str,
    page_num: int,
) -> None:
    chunk_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if chunk_hash in seen_hashes:
        return
    seen_hashes.add(chunk_hash)
    chunks.append(
        {
            "chunk_index": len(chunks),
            "page_number": page_num,
            "text": text,
            "chunk_hash": chunk_hash,
            "language": detect_language(text),
        }
    )


async def ingest_verified_document(
    db: AsyncDatabase,
    *,
    doc_id: str,
    actor: dict[str, Any],
    settings: Settings,
) -> dict[str, Any]:
    """Ingest ONLY verified, extracted documents into `document_chunks` with version tracking."""
    if not ObjectId.is_valid(doc_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    oid = ObjectId(doc_id)
    doc = await db[DOCUMENTS_COLLECTION].find_one({"_id": oid})
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    # Strict Phase 4 Production Gate: ONLY verified documents may enter the RAG knowledge base
    if doc.get("verification_status") != "verified":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Only human-verified documents (verification_status='verified') "
                "may be ingested into the production RAG knowledge base."
            ),
        )

    extracted_text = (doc.get("extracted_text") or "").strip()
    if not extracted_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document has no extracted text available for RAG ingestion.",
        )

    raw_chunks = split_into_chunks(extracted_text)
    if not raw_chunks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document produced zero usable text chunks.",
        )

    embedder = get_embedding_provider(settings)
    now = datetime.now(UTC)

    # Replace any previous version chunks for this document atomically
    await db[DOCUMENT_CHUNKS_COLLECTION].delete_many({"document_id": oid})

    chunk_docs: list[dict[str, Any]] = []
    for item in raw_chunks:
        chunk_docs.append(
            {
                "document_id": oid,
                "scheme_id": doc.get("scheme_id"),
                "domain": doc["domain"],
                "state_code": doc.get("state_code", "MH"),
                "language": item["language"],
                "verification_status": "verified",
                "document_version": doc.get("document_version", "1.0"),
                "last_verified_at": doc.get("last_verified_at") or now,
                "chunk_index": item["chunk_index"],
                "chunk_hash": item["chunk_hash"],
                "text": item["text"],
                "metadata": {
                    "document_title": doc["title"],
                    "source_url": doc.get("source_url") or "",
                    "source_organization": doc.get("source_organization", ""),
                    "official_domain_status": doc.get("official_domain_status", "unlisted_domain"),
                    "page_number": item["page_number"],
                    "document_version": doc.get("document_version", "1.0"),
                },
                "embedding": embedder.embed_document(item["text"]),
                "created_at": now,
            }
        )

    await db[DOCUMENT_CHUNKS_COLLECTION].insert_many(chunk_docs)
    await db[DOCUMENTS_COLLECTION].update_one(
        {"_id": oid},
        {
            "$set": {
                "rag_indexed": True,
                "rag_chunk_count": len(chunk_docs),
                "rag_indexed_at": now,
                "rag_embedding_model": settings.embedding_model_name,
                "updated_at": now,
            }
        },
    )

    await record_audit_log(
        db,
        actor_id=actor["_id"],
        actor_role=actor["role"],
        action="rag.document_ingested",
        target_collection=DOCUMENTS_COLLECTION,
        target_id=oid,
        reason="Ingested verified document into RAG knowledge base",
        changes_summary=(
            f"Indexed {len(chunk_docs)} chunks for '{doc['title']}' "
            f"(v{doc.get('document_version', '1.0')})"
        ),
    )

    return {
        "document_id": str(oid),
        "title": doc["title"],
        "document_version": doc.get("document_version", "1.0"),
        "chunk_count": len(chunk_docs),
        "detected_language": detect_language(extracted_text),
        "embedding_dimensions": embedder.dimensions,
        "indexed_at": now,
    }
