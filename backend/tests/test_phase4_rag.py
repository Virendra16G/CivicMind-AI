"""Phase 4 RAG tests: verified ingestion gate, hybrid retrieval, chat, feedback & Golden QA eval."""

import json
import statistics
from datetime import UTC, datetime
from pathlib import Path

import pytest
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.database.indexes import (
    AI_TELEMETRY_COLLECTION,
    AUDIT_LOGS_COLLECTION,
    AUTH_TOKENS_COLLECTION,
    CHAT_MESSAGES_COLLECTION,
    CHAT_SESSIONS_COLLECTION,
    DOCUMENT_CHUNKS_COLLECTION,
    DOCUMENTS_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.main import app
from app.modules.rag.llm import verify_and_sanitize_citations
from app.modules.rag.retriever import RetrievedChunk

GOLDEN_PATH = Path(__file__).parent / "rag_eval" / "golden_qa.json"
P4_CIT = "p4_citizen@example.com"
P4_ADMIN = "p4_admin@example.com"


@pytest.fixture
async def rag_env():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)

    async def _cleanup():
        old_docs = await db[DOCUMENTS_COLLECTION].find(
            {"source_organization": {"$regex": "^P4 Eval"}}
        ).to_list(length=50)
        doc_ids = [d["_id"] for d in old_docs]
        if doc_ids:
            await db[DOCUMENT_CHUNKS_COLLECTION].delete_many({"document_id": {"$in": doc_ids}})
            await db[DOCUMENTS_COLLECTION].delete_many({"_id": {"$in": doc_ids}})
        for email in (P4_CIT, P4_ADMIN):
            u = await db[USERS_COLLECTION].find_one({"email": email})
            if u:
                uid = u["_id"]
                await db[CHAT_MESSAGES_COLLECTION].delete_many({"user_id": uid})
                await db[CHAT_SESSIONS_COLLECTION].delete_many({"user_id": uid})
                await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": uid})
                await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": uid})
                await db[AUDIT_LOGS_COLLECTION].delete_many({"actor_id": uid})
                await db[USERS_COLLECTION].delete_one({"_id": uid})

    await _cleanup()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        for email, role in ((P4_CIT, "citizen"), (P4_ADMIN, "admin")):
            reg = await ac.post(
                "/api/v1/auth/register",
                json={"full_name": f"P4 {role}", "email": email, "password": "Password123"},
            )
            await db[USERS_COLLECTION].update_one(
                {"_id": ObjectId(reg.json()["user"]["id"])},
                {"$set": {"role": role, "is_verified": True}},
            )
        headers = {}
        for key, email in (("cit", P4_CIT), ("admin", P4_ADMIN)):
            login = await ac.post(
                "/api/v1/auth/login",
                headers={"X-Client-Type": "mobile"},
                json={"email": email, "password": "Password123"},
            )
            headers[key] = {"Authorization": f"Bearer {login.json()['access_token']}"}
        yield ac, headers, db

    await _cleanup()
    auth_rate_limiter.reset()
    await mongodb_manager.disconnect()


async def test_unverified_document_blocked_from_rag_ingestion(rag_env):
    client, h, db = rag_env
    now = datetime.now(UTC)
    admin = await db[USERS_COLLECTION].find_one({"email": P4_ADMIN})
    res = await db[DOCUMENTS_COLLECTION].insert_one(
        {
            "title": "Unverified Draft Circular",
            "original_filename": "draft.pdf",
            "storage_path": "",
            "domain": "scholarship",
            "state_code": "MH",
            "source_organization": "P4 Eval Unverified",
            "official_domain_status": "allowlisted_official",
            "retrieval_date": now,
            "document_version": "1.0",
            "content_hash": "p4_unverified_hash_0001",
            "file_size_bytes": 100,
            "mime_type": "application/pdf",
            "page_count": 1,
            "char_count": 50,
            "processing_status": "extracted",
            "extracted_text": "Unverified text should never enter RAG.",
            "verification_status": "pending_review",
            "uploaded_by": admin["_id"],
            "created_at": now,
            "updated_at": now,
        }
    )
    ingest = await client.post(
        f"/api/v1/cms/documents/{res.inserted_id}/ingest",
        headers=h["admin"],
    )
    assert ingest.status_code == 400
    assert "verified" in ingest.json()["error"]["message"].lower()


async def test_golden_qa_rag_evaluation_and_chat_lifecycle(rag_env):
    client, h, db = rag_env
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    now = datetime.now(UTC)
    admin = await db[USERS_COLLECTION].find_one({"email": P4_ADMIN})

    # Seed and ingest verified golden corpus documents via real ingestion API
    allowed_urls: set[str] = set()
    for idx, doc in enumerate(golden["corpus"]):
        allowed_urls.add(doc["source_url"].rstrip("/"))
        ins = await db[DOCUMENTS_COLLECTION].insert_one(
            {
                "title": doc["title"],
                "original_filename": f"golden_{idx}.pdf",
                "storage_path": "",
                "domain": doc["domain"],
                "state_code": doc["state_code"],
                "source_url": doc["source_url"],
                "source_organization": f"P4 Eval {doc['source_organization']}",
                "official_domain_status": "allowlisted_official",
                "retrieval_date": now,
                "last_verified_at": now,
                "document_version": doc["document_version"],
                "content_hash": f"p4_golden_hash_{idx}",
                "file_size_bytes": len(doc["text"]),
                "mime_type": "application/pdf",
                "page_count": 2,
                "char_count": len(doc["text"]),
                "processing_status": "extracted",
                "extracted_text": doc["text"],
                "verification_status": "verified",
                "uploaded_by": admin["_id"],
                "created_at": now,
                "updated_at": now,
            }
        )
        ing = await client.post(
            f"/api/v1/cms/documents/{ins.inserted_id}/ingest",
            headers=h["admin"],
        )
        assert ing.status_code == 200
        assert ing.json()["chunk_count"] >= 1

    # Run full Golden QA evaluation
    answerable_total = 0
    retrieval_hits = 0
    grounded_hits = 0
    false_abstentions = 0
    trap_total = 0
    trap_abstentions = 0
    citation_total = 0
    citation_valid = 0
    latencies: list[int] = []
    last_session_id = None
    last_message_id = None

    for case in golden["queries"]:
        resp = await client.post(
            "/api/v1/ai/chat",
            headers=h["cit"],
            json={
                "query": case["query"],
                "domain": case["domain"],
                "language": case["language"],
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        latencies.append(body["latency_ms"])
        last_session_id = body["session_id"]
        last_message_id = body["message_id"]

        if case["expected_abstain"]:
            trap_total += 1
            if body["abstained"] is True and len(body["citations"]) == 0:
                trap_abstentions += 1
        else:
            answerable_total += 1
            if body["abstained"]:
                false_abstentions += 1
            else:
                titles = [c["document_title"] for c in body["citations"][:3]]
                if case["expected_title"] in titles:
                    retrieval_hits += 1
                if any(kw.lower() in body["answer"].lower() for kw in case["expected_keywords"]):
                    grounded_hits += 1
                for cit in body["citations"]:
                    citation_total += 1
                    if cit["source_url"].rstrip("/") in allowed_urls:
                        citation_valid += 1

    recall_at_3 = retrieval_hits / answerable_total
    grounded_rate = grounded_hits / answerable_total
    abstention_acc = trap_abstentions / trap_total
    false_abstention_rate = false_abstentions / answerable_total
    citation_integrity = citation_valid / max(1, citation_total)
    avg_latency_ms = round(statistics.mean(latencies), 1)

    print(
        f"\n[PHASE 4 RAG EVAL] Recall@3={recall_at_3:.0%}, Grounded={grounded_rate:.0%}, "
        f"CitationIntegrity={citation_integrity:.0%}, AbstentionAcc={abstention_acc:.0%}, "
        f"FalseAbstention={false_abstention_rate:.0%}, AvgLatency={avg_latency_ms}ms"
    )

    assert recall_at_3 >= 0.85
    assert grounded_rate >= 0.85
    assert citation_integrity == 1.0
    assert abstention_acc == 1.0
    assert false_abstention_rate <= 0.10

    # Verify session history, feedback, suggested questions & telemetry
    sugg = await client.get("/api/v1/ai/suggested-questions")
    assert sugg.status_code == 200 and len(sugg.json()) >= 5

    sessions = await client.get("/api/v1/ai/sessions", headers=h["cit"])
    assert sessions.status_code == 200 and len(sessions.json()) >= 1

    detail = await client.get(f"/api/v1/ai/sessions/{last_session_id}", headers=h["cit"])
    assert detail.status_code == 200 and len(detail.json()["messages"]) == 2

    fb = await client.post(
        f"/api/v1/ai/messages/{last_message_id}/feedback",
        headers=h["cit"],
        json={"rating": "helpful", "comment": "Accurate Marathi/English citation"},
    )
    assert fb.status_code == 200

    assert await db[AI_TELEMETRY_COLLECTION].count_documents({}) >= len(golden["queries"])


def test_post_generation_citation_sanitizer_strips_unverified_urls():
    chunk = RetrievedChunk(
        chunk_id="1",
        document_id="d1",
        document_title="Official GR",
        source_url="https://mahadbt.maharashtra.gov.in/",
        source_organization="Govt",
        page_number=1,
        domain="scholarship",
        state_code="MH",
        language="en",
        document_version="1.0",
        last_verified_at=None,
        text="Official text",
        vector_score=0.9,
        lexical_score=0.9,
        rrf_score=0.03,
        lexical_overlap=3,
    )
    dirty = (
        "Apply at https://mahadbt.maharashtra.gov.in/ [Source 1] "
        "or fake https://evil-phishing-site.example.com/apply [Source 99]."
    )
    cleaned = verify_and_sanitize_citations(dirty, [chunk])
    assert "https://mahadbt.maharashtra.gov.in/" in cleaned
    assert "evil-phishing-site.example.com" not in cleaned
    assert "[Source 99]" not in cleaned
