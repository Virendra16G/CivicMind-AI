"""Phase 2 workflow tests: draft/review/publish/archive, RBAC, sample separation, expiry."""

from datetime import UTC, datetime, timedelta

import pytest
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.database.indexes import (
    AUDIT_LOGS_COLLECTION,
    AUTH_TOKENS_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    SCHEMES_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.database.seed import seed_sample_schemes
from app.main import app

WF_CITIZEN = "wf_citizen@example.com"
WF_CM = "wf_cm@example.com"
WF_ADMIN = "wf_admin@example.com"
WF_SLUG = "official-verified-workflow-test"
EXPIRED_SLUG = "official-expired-workflow-test"


@pytest.fixture
async def wf_env():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)
    await seed_sample_schemes(db)

    async def _cleanup():
        await db[SCHEMES_COLLECTION].delete_many({"slug": {"$in": [WF_SLUG, EXPIRED_SLUG]}})
        for email in (WF_CITIZEN, WF_CM, WF_ADMIN):
            doc = await db[USERS_COLLECTION].find_one({"email": email})
            if doc:
                uid = doc["_id"]
                await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": uid})
                await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": uid})
                await db[AUDIT_LOGS_COLLECTION].delete_many({"actor_id": uid})
                await db[USERS_COLLECTION].delete_one({"_id": uid})

    await _cleanup()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        for email, role in (
            (WF_CITIZEN, "citizen"),
            (WF_CM, "content_manager"),
            (WF_ADMIN, "admin"),
        ):
            reg = await ac.post(
                "/api/v1/auth/register",
                json={"full_name": f"WF {role}", "email": email, "password": "Password123"},
            )
            await db[USERS_COLLECTION].update_one(
                {"_id": ObjectId(reg.json()["user"]["id"])},
                {"$set": {"role": role, "is_verified": True}},
            )

        headers = {}
        for key, email in (("cit", WF_CITIZEN), ("cm", WF_CM), ("admin", WF_ADMIN)):
            login = await ac.post(
                "/api/v1/auth/login",
                headers={"X-Client-Type": "mobile"},
                json={"email": email, "password": "Password123"},
            )
            headers[key] = {"Authorization": f"Bearer {login.json()['access_token']}"}
        yield ac, headers

    await _cleanup()
    auth_rate_limiter.reset()
    await mongodb_manager.disconnect()


async def test_editorial_workflow_draft_review_publish_archive_and_audit(wf_env):
    client, h = wf_env
    base_payload = {
        "slug": WF_SLUG,
        "domain": "welfare",
        "sub_category": "health",
        "level": "state",
        "state_code": "MH",
        "is_sample_record": False,
        "source_name": "State Health Assurance Society",
        "department": {"en": "Public Health Dept", "mr": "सार्वजनिक आरोग्य विभाग"},
        "title": {"en": "Verified Workflow Scheme", "mr": "प्रमाणित कार्यप्रवाह योजना"},
        "summary": {"en": "Official workflow test.", "mr": "अधिकृत चाचणी."},
        "official_url": "https://jeevandayee.gov.in/",
        "status": "draft",
    }

    # Content Manager cannot directly publish a scheme -> 403
    direct_pub = await client.post(
        "/api/v1/schemes",
        headers=h["cm"],
        json={**base_payload, "status": "published"},
    )
    assert direct_pub.status_code == 403

    # Content Manager creates draft -> 201
    created = await client.post("/api/v1/schemes", headers=h["cm"], json=base_payload)
    assert created.status_code == 201
    scheme_id = created.json()["id"]
    assert created.json()["status"] == "draft"
    assert created.json()["data_origin"] == "verified_official"

    # Draft is NOT visible to public/citizens -> 404
    hidden = await client.get(f"/api/v1/schemes/{WF_SLUG}")
    assert hidden.status_code == 404

    # Content Manager submits for review -> pending_review
    sub = await client.post(
        f"/api/v1/schemes/{scheme_id}/submit-review",
        headers=h["cm"],
        json={"reason": "Completed document & official URL check"},
    )
    assert sub.status_code == 200
    assert sub.json()["status"] == "pending_review"

    # Content Manager cannot publish or archive -> 403
    cm_pub = await client.post(
        f"/api/v1/schemes/{scheme_id}/publish",
        headers=h["cm"],
        json={"reason": "Unauthorized publish attempt"},
    )
    assert cm_pub.status_code == 403

    # Admin approves and publishes -> published + last_verified_at set
    pub = await client.post(
        f"/api/v1/schemes/{scheme_id}/publish",
        headers=h["admin"],
        json={"reason": "Verified against official government portal"},
    )
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"
    assert pub.json()["last_verified_at"] is not None

    # Now visible to Citizens, and separated from sample records via include_samples=false
    visible = await client.get(f"/api/v1/schemes/{WF_SLUG}")
    assert visible.status_code == 200

    official_only = await client.get("/api/v1/schemes?include_samples=false")
    assert official_only.status_code == 200
    assert all(item["is_sample_record"] is False for item in official_only.json()["items"])
    assert any(item["slug"] == WF_SLUG for item in official_only.json()["items"])

    # Admin archives -> archived and hidden from Citizens
    arch = await client.post(
        f"/api/v1/schemes/{scheme_id}/archive",
        headers=h["admin"],
        json={"reason": "Scheme superseded by new GR"},
    )
    assert arch.status_code == 200
    assert arch.json()["status"] == "archived"

    after_arch = await client.get(f"/api/v1/schemes/{WF_SLUG}")
    assert after_arch.status_code == 404

    # Audit log recorded submit, publish, and archive
    logs = await client.get("/api/v1/admin/audit-logs", headers=h["admin"])
    actions = {item["action"] for item in logs.json()["items"]}
    expected_actions = {
        "scheme.created",
        "scheme.submitted_for_review",
        "scheme.published",
        "scheme.archived",
    }
    assert expected_actions <= actions


async def test_expired_scheme_flag_and_invalid_inputs(wf_env):
    client, h = wf_env
    past_deadline = (datetime.now(UTC) - timedelta(days=5)).isoformat()

    created = await client.post(
        "/api/v1/schemes",
        headers=h["admin"],
        json={
            "slug": EXPIRED_SLUG,
            "domain": "scholarship",
            "sub_category": "merit",
            "level": "state",
            "state_code": "MH",
            "is_sample_record": False,
            "department": {"en": "Edu Dept", "mr": "शिक्षण विभाग"},
            "title": {"en": "Expired Scholarship", "mr": "मुदत संपलेली शिष्यवृत्ती"},
            "summary": {"en": "Past deadline test.", "mr": "चाचणी."},
            "official_url": "https://mahadbt.maharashtra.gov.in/",
            "deadline": past_deadline,
            "is_rolling_deadline": False,
            "status": "published",
        },
    )
    assert created.status_code == 201
    assert created.json()["is_expired"] is True

    # Invalid URL & negative income query rejected with 422
    bad_url = await client.post(
        "/api/v1/schemes",
        headers=h["admin"],
        json={
            "slug": "bad-url-scheme",
            "domain": "scholarship",
            "sub_category": "merit",
            "department": {"en": "D", "mr": "ड"},
            "title": {"en": "T", "mr": "ट"},
            "summary": {"en": "S", "mr": "स"},
            "official_url": "not-a-valid-url",
        },
    )
    assert bad_url.status_code == 422

    bad_filter = await client.get("/api/v1/schemes?max_income=-500")
    assert bad_filter.status_code == 422
