"""Hybrid Retrieval Engine: Vector + Keyword (BM25-style) + RRF + Deduplication."""

import math
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import Settings
from app.database.indexes import DOCUMENT_CHUNKS_COLLECTION
from app.modules.rag.embeddings import _BILINGUAL_ANCHORS, get_embedding_provider

CALIBRATION_PATH = Path(__file__).parent / "calibration.yaml"
_WORD_RE = re.compile(r"[\w\u0900-\u097F]+", re.UNICODE)
_STOPWORDS = {
    "the", "is", "are", "for", "and", "to", "of", "in", "on", "a", "an", "what",
    "which", "how", "can", "i", "am", "this", "that", "do", "does", "be", "my",
    "me", "with", "from", "by", "or", "at", "about", "please", "tell",
    "काय", "कसे", "आहे", "आहेत", "साठी", "माझी", "मला", "मी", "कोणत्या", "या",
}


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_title: str
    source_url: str
    source_organization: str
    page_number: int
    domain: str
    state_code: str
    language: str
    document_version: str
    last_verified_at: Any
    text: str
    vector_score: float
    lexical_score: float
    rrf_score: float
    lexical_overlap: int


@lru_cache
def load_calibration(path: Path = CALIBRATION_PATH) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return data.get("thresholds", {})


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    return max(0.0, min(1.0, dot))


def _query_terms(text: str) -> set[str]:
    norm = unicodedata.normalize("NFC", text).lower()
    raw = {t for t in _WORD_RE.findall(norm) if len(t) >= 2 and t not in _STOPWORDS}
    expanded = set(raw)
    for tok in raw:
        for mr_anchor, en_list in _BILINGUAL_ANCHORS.items():
            if mr_anchor in tok:
                expanded.update(en_list)
            elif tok in en_list:
                expanded.add(mr_anchor)
    return expanded


def _lexical_score(query_terms: set[str], doc_text: str) -> tuple[float, int]:
    if not query_terms:
        return 0.0, 0
    doc_norm = unicodedata.normalize("NFC", doc_text).lower()
    doc_tokens = _WORD_RE.findall(doc_norm)
    if not doc_tokens:
        return 0.0, 0
    doc_set = set(doc_tokens)
    overlap = sum(1 for t in query_terms if t in doc_set or any(t in dt for dt in doc_set))
    if overlap == 0:
        return 0.0, 0
    # Normalized BM25-inspired saturation score
    norm_factor = 1.2 * (0.25 + 0.75 * len(doc_tokens) / 120.0)
    tf_sum = sum(
        (doc_tokens.count(t) * 2.2) / (doc_tokens.count(t) + norm_factor)
        for t in query_terms
        if t in doc_set
    )
    score = (overlap / len(query_terms)) * 0.6 + min(1.0, math.log1p(tf_sum) / 2.5) * 0.4
    return round(score, 4), overlap


async def hybrid_retrieve(
    db: AsyncDatabase,
    *,
    query: str,
    settings: Settings,
    domain: str | None = None,
    state_code: str | None = None,
    top_k: int | None = None,
) -> list[RetrievedChunk]:
    """Run verified-only hybrid vector + keyword retrieval with RRF and deduplication."""
    cal = load_calibration()
    rrf_k = int(cal.get("rrf_k", 60))
    limit = top_k or int(cal.get("top_k_final", 5))

    embedder = get_embedding_provider(settings)
    q_vec = embedder.embed_query(query)
    q_terms = _query_terms(query)

    # Strict verified-only metadata filter
    mongo_filter: dict[str, Any] = {"verification_status": "verified"}
    if domain:
        mongo_filter["domain"] = domain
    if state_code and state_code.upper() != "ALL":
        mongo_filter["state_code"] = {"$in": [state_code.upper(), "CENTRAL"]}

    if settings.rag_retrieval_backend == "atlas":
        # Atlas M0 Vector Search lane (2-index budget: vector_index_chunks)
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "vector_index_chunks",
                    "path": "embedding",
                    "queryVector": q_vec,
                    "numCandidates": 60,
                    "limit": 20,
                    "filter": mongo_filter,
                }
            }
        ]
        candidates = await db[DOCUMENT_CHUNKS_COLLECTION].aggregate(pipeline).to_list(length=20)
    else:
        candidates = await db[DOCUMENT_CHUNKS_COLLECTION].find(mongo_filter).to_list(length=500)

    if not candidates:
        return []

    scored_rows: list[tuple[dict[str, Any], float, float, int]] = []
    for doc in candidates:
        vec_score = _cosine_similarity(q_vec, doc.get("embedding") or [])
        lex_score, overlap = _lexical_score(
            q_terms,
            f"{doc.get('metadata', {}).get('document_title', '')} {doc.get('text', '')}",
        )
        scored_rows.append((doc, vec_score, lex_score, overlap))

    # Rank by vector lane and lexical lane independently, then combine with RRF
    by_vec = sorted(range(len(scored_rows)), key=lambda i: scored_rows[i][1], reverse=True)
    by_lex = sorted(range(len(scored_rows)), key=lambda i: scored_rows[i][2], reverse=True)
    vec_rank = {idx: rank + 1 for rank, idx in enumerate(by_vec)}
    lex_rank = {idx: rank + 1 for rank, idx in enumerate(by_lex)}

    fused: list[RetrievedChunk] = []
    seen_hashes: set[str] = set()

    ordered_indices = sorted(
        range(len(scored_rows)),
        key=lambda i: (1.0 / (rrf_k + vec_rank[i])) + (1.0 / (rrf_k + lex_rank[i])),
        reverse=True,
    )

    for i in ordered_indices:
        doc, vec_score, lex_score, overlap = scored_rows[i]
        chash = doc.get("chunk_hash") or str(doc["_id"])
        if chash in seen_hashes:
            continue
        seen_hashes.add(chash)

        rrf_score = round((1.0 / (rrf_k + vec_rank[i])) + (1.0 / (rrf_k + lex_rank[i])), 6)
        meta = doc.get("metadata") or {}
        fused.append(
            RetrievedChunk(
                chunk_id=str(doc["_id"]),
                document_id=str(doc["document_id"]),
                document_title=meta.get("document_title", "Verified Official Document"),
                source_url=meta.get("source_url", ""),
                source_organization=meta.get("source_organization", ""),
                page_number=int(meta.get("page_number", 1)),
                domain=doc["domain"],
                state_code=doc.get("state_code", "MH"),
                language=doc.get("language", "en"),
                document_version=doc.get("document_version", "1.0"),
                last_verified_at=doc.get("last_verified_at"),
                text=doc["text"],
                vector_score=round(vec_score, 4),
                lexical_score=round(lex_score, 4),
                rrf_score=rrf_score,
                lexical_overlap=overlap,
            )
        )
        if len(fused) >= limit:
            break

    return fused


def passes_confidence_gate(chunks: list[RetrievedChunk]) -> bool:
    """Apply empirically calibrated confidence thresholds to decide answer vs abstention."""
    if not chunks:
        return False
    cal = load_calibration()
    min_vec = float(cal.get("min_vector_score", 0.16))
    min_rrf = float(cal.get("min_rrf_score", 0.015))
    min_overlap = int(cal.get("min_lexical_overlap", 1))

    top = chunks[0]
    return (
        top.vector_score >= min_vec
        and top.rrf_score >= min_rrf
        and top.lexical_overlap >= min_overlap
    )
