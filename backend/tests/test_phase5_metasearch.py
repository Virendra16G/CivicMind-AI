"""Phase 5 tests: metasearch providers, dedup, trust tiers, review queue & RAG handoff."""

import httpx
import pytest
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.database.indexes import (
    AUDIT_LOGS_COLLECTION,
    AUTH_TOKENS_COLLECTION,
    CHAT_MESSAGES_COLLECTION,
    CHAT_SESSIONS_COLLECTION,
    DOCUMENT_CHUNKS_COLLECTION,
    DOCUMENTS_COLLECTION,
    METASEARCH_CACHE_COLLECTION,
    METASEARCH_QUEUE_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.database.seed import seed_official_domains
from app.main import app
from app.modules.metasearch.classifier import classify_search_query
from app.modules.metasearch.providers import RawSearchResult
from app.modules.metasearch.service import run_metasearch
from app.modules.metasearch.validator import canonicalize_url, classify_source_trust
from app.schemas.metasearch import MetasearchQueryRequest

P5_CIT = "p5_citizen@example.com"
P5_ADMIN = "p5_admin@example.com"
TEST_OFFICIAL_URL = "https://mahadbt.maharashtra.gov.in/SchemeData/phase5-test-notice"
TEST_SPAM_URL = "https://spam-blog.example.com/100-free-money"


class _HealthyStubProvider:
    name = "searxng_stub"

    async def search(self, query: str, *, language: str = "en", max_results: int = 10):
        return [
            RawSearchResult(
                title="MahaDBT Post-Matric Scholarship Notification 2026-03-15",
                url=f"{TEST_OFFICIAL_URL}?utm_source=test",
                snippet="Official Maharashtra scholarship notification for students.",
                provider=self.name,
                published_date="2026-03-15",
                rank=1,
            ),
            RawSearchResult(
                title="100% FREE MONEY CLICK HERE NOW!!!",
                url=TEST_SPAM_URL,
                snippet="Guaranteed loan click here now!!!",
                provider=self.name,
                rank=2,
            ),
            RawSearchResult(
                title="Unlisted Gov Looking Portal",
                url="https://random-unlisted-portal.gov.in/scheme",
                snippet="Not on curated allowlist.",
                provider=self.name,
                rank=3,
            ),
            RawSearchResult(
                title="SSRF Localhost Attack",
                url="http://127.0.0.1:8000/admin",
                snippet="Must be dropped.",
                provider=self.name,
                rank=4,
            ),
        ]


class _DuplicateAndSecondaryProvider:
    name = "brave_stub"

    async def search(self, query: str, *, language: str = "en", max_results: int = 10):
        return [
            RawSearchResult(
                title="MahaDBT Post-Matric Scholarship Notification 2026-03-15",
                url=f"{TEST_OFFICIAL_URL}/",
                snippet=(
                    "Richer snippet: Official Maharashtra scholarship notification "
                    "for OBC and EWS college students with 2026 deadlines."
                ),
                provider=self.name,
                rank=1,
            )
        ]


class _TimeoutProvider:
    name = "failing_provider"

    async def search(self, query: str, *, language: str = "en", max_results: int = 10):
        raise httpx.ReadTimeout("Simulated provider timeout")


@pytest.fixture
async def p5_env():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)
    await seed_official_domains(db)

    async def _cleanup():
        await db[METASEARCH_QUEUE_COLLECTION].delete_many(
            {"url": {"$in": [TEST_OFFICIAL_URL, TEST_SPAM_URL]}}
        )
        await db[METASEARCH_CACHE_COLLECTION].delete_many({})
        docs = await db[DOCUMENTS_COLLECTION].find(
            {"source_organization": {"$regex": "^P5 Meta"}}
        ).to_list(length=20)
        dids = [d["_id"] for d in docs]
        if dids:
            await db[DOCUMENT_CHUNKS_COLLECTION].delete_many({"document_id": {"$in": dids}})
            await db[DOCUMENTS_COLLECTION].delete_many({"_id": {"$in": dids}})
        for email in (P5_CIT, P5_ADMIN):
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
        for email, role in ((P5_CIT, "citizen"), (P5_ADMIN, "admin")):
            reg = await ac.post(
                "/api/v1/auth/register",
                json={"full_name": f"P5 {role}", "email": email, "password": "Password123"},
            )
            await db[USERS_COLLECTION].update_one(
                {"_id": ObjectId(reg.json()["user"]["id"])},
                {"$set": {"role": role, "is_verified": True}},
            )
        headers = {}
        for key, email in (("cit", P5_CIT), ("admin", P5_ADMIN)):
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


def test_query_classification_and_ssrf_url_canonicalization():
    assert classify_search_query("Maharashtra OBC scholarship deadline")[0] == "scholarship"
    assert classify_search_query("शेतकरी ठिबक सिंचन अनुदान")[0] == "agriculture"
    assert classify_search_query("women welfare scheme Maharashtra")[0] == "welfare"

    # SSRF / private IPs & javascript URLs rejected
    assert canonicalize_url("http://127.0.0.1:8000/secret")[0] is None
    assert canonicalize_url("http://169.254.169.254/latest/meta-data")[0] is None
    assert canonicalize_url("javascript:alert(1)")[0] is None

    # Tracking params stripped for dedup
    c1, _ = canonicalize_url("https://mahadbt.maharashtra.gov.in/home/?utm_source=abc")
    c2, _ = canonicalize_url("http://mahadbt.maharashtra.gov.in/home")
    assert c1 == c2


async def test_metasearch_dedup_timeout_resilience_and_trust_tiers(p5_env):
    _client, _h, db = p5_env
    res = await run_metasearch(
        db,
        payload=MetasearchQueryRequest(query="Maharashtra scholarship notification 2026"),
        settings=get_settings(),
        providers_override=[
            _HealthyStubProvider(),
            _DuplicateAndSecondaryProvider(),
            _TimeoutProvider(),
        ],
    )

    # Provider failure recorded gracefully without crashing search
    assert any("failing_provider" in err for err in res.provider_errors)

    # Official allowlisted URL deduplicated across 2 providers and NOT auto-verified
    assert len(res.official_and_institutional_results) == 1
    top = res.official_and_institutional_results[0]
    assert top.trust_tier == "recognized_institutional_source"
    assert set(top.found_by) == {"searxng_stub", "brave_stub"}
    assert top.published_date == "2026-03-15"

    # Unlisted .gov.in is NOT promoted to official/verified; spam is downgraded; localhost dropped
    gen_hosts = {r.hostname for r in res.general_and_unverified_results}
    assert "random-unlisted-portal.gov.in" in gen_hosts
    assert "127.0.0.1" not in gen_hosts
    spam = next(
        r for r in res.general_and_unverified_results if r.hostname == "spam-blog.example.com"
    )
    assert spam.trust_tier == "unverified_source"

    # Redirect across hosts downgrades allowlisted domain to unverified_source
    tier, _, _ = await classify_source_trust(
        db,
        canonical_url=TEST_OFFICIAL_URL,
        hostname="mahadbt.maharashtra.gov.in",
        title="Redirected",
        snippet="Test",
        redirect_warning="Redirected across hosts (mahadbt.maharashtra.gov.in -> evil.com).",
    )
    assert tier == "unverified_source"


async def test_admin_review_queue_approval_ingests_into_phase4_rag(p5_env):
    client, h, _db = p5_env

    # Queue official result & spam result
    q_good = await client.post(
        "/api/v1/metasearch/queue",
        headers=h["cit"],
        json={
            "title": "MahaDBT Phase5 Verified Notice",
            "url": TEST_OFFICIAL_URL,
            "snippet": "Official scholarship notice.",
            "domain": "scholarship",
            "state_code": "MH",
        },
    )
    assert q_good.status_code == 201
    good_id = q_good.json()["id"]

    q_spam = await client.post(
        "/api/v1/metasearch/queue",
        headers=h["cit"],
        json={
            "title": "Misleading Blog",
            "url": TEST_SPAM_URL,
            "snippet": "Outdated blog post.",
            "domain": "scholarship",
        },
    )
    assert q_spam.status_code == 201
    spam_id = q_spam.json()["id"]

    # Citizen cannot view or approve admin review queue -> 403
    assert (await client.get("/api/v1/admin/metasearch/queue", headers=h["cit"])).status_code == 403

    # Admin rejects spam item
    rej = await client.post(
        f"/api/v1/admin/metasearch/queue/{spam_id}/reject",
        headers=h["admin"],
        json={"reason": "Misleading unverified third-party blog"},
    )
    assert rej.status_code == 200
    assert rej.json()["review_status"] == "rejected"

    # Admin approves official item -> automatically ingested into Phase 4 RAG!
    app_res = await client.post(
        f"/api/v1/admin/metasearch/queue/{good_id}/approve",
        headers=h["admin"],
        json={
            "source_organization": "P5 Meta MahaDBT Directorate",
            "document_version": "2026.5",
            "verified_content": (
                "MahaDBT Phase5 Special Solar Hostel Stipend Notice: Eligible Maharashtra "
                "hostel students receive solar study lamp grant upon submitting bonafide "
                "certificate."
            ),
            "reason": "Verified against official MahaDBT circular",
        },
    )
    assert app_res.status_code == 200
    assert app_res.json()["review_status"] == "approved_and_ingested"
    assert app_res.json()["ingested_chunk_count"] >= 1

    # Immediately query Phase 4 RAG chat and verify the approved document is retrieved & cited!
    chat = await client.post(
        "/api/v1/ai/chat",
        headers=h["cit"],
        json={
            "query": "What is the MahaDBT Phase5 solar hostel stipend bonafide requirement?",
            "domain": "scholarship",
            "language": "en",
        },
    )
    assert chat.status_code == 200
    assert chat.json()["abstained"] is False
    assert any(c["source_url"] == TEST_OFFICIAL_URL for c in chat.json()["citations"])
