"""Phase 2 tests: schemes CRUD, search, filtering, pagination, eligibility, saved & viewed."""

import pytest
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.database.indexes import (
    AUDIT_LOGS_COLLECTION,
    AUTH_TOKENS_COLLECTION,
    CITIZEN_PROFILES_COLLECTION,
    RECENTLY_VIEWED_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    SAVED_SCHEMES_COLLECTION,
    SCHEMES_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.database.seed import seed_sample_schemes
from app.main import app

P2_CITIZEN = "phase2_citizen@example.com"
P2_CURATOR = "phase2_curator@example.com"
CUSTOM_SLUG = "sample-phase2-crud-test-scheme"


@pytest.fixture
async def p2_env():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)
    await seed_sample_schemes(db)

    async def _cleanup():
        await db[SCHEMES_COLLECTION].delete_many({"slug": CUSTOM_SLUG})
        for email in (P2_CITIZEN, P2_CURATOR):
            doc = await db[USERS_COLLECTION].find_one({"email": email})
            if doc:
                uid = doc["_id"]
                await db[CITIZEN_PROFILES_COLLECTION].delete_many({"user_id": uid})
                await db[SAVED_SCHEMES_COLLECTION].delete_many({"user_id": uid})
                await db[RECENTLY_VIEWED_COLLECTION].delete_many({"user_id": uid})
                await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": uid})
                await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": uid})
                await db[AUDIT_LOGS_COLLECTION].delete_many({"actor_id": uid})
                await db[USERS_COLLECTION].delete_one({"_id": uid})

    await _cleanup()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        reg_cit = await ac.post(
            "/api/v1/auth/register",
            json={"full_name": "Phase2 Citizen", "email": P2_CITIZEN, "password": "Password123"},
        )
        await ac.post(
            "/api/v1/auth/verify-email",
            json={"token": reg_cit.json()["dev_verification_token"]},
        )
        reg_cm = await ac.post(
            "/api/v1/auth/register",
            json={"full_name": "Phase2 Curator", "email": P2_CURATOR, "password": "Password123"},
        )
        await db[USERS_COLLECTION].update_one(
            {"_id": ObjectId(reg_cm.json()["user"]["id"])},
            {"$set": {"role": "content_manager", "is_verified": True}},
        )

        l_cit = await ac.post(
            "/api/v1/auth/login",
            headers={"X-Client-Type": "mobile"},
            json={"email": P2_CITIZEN, "password": "Password123"},
        )
        l_cm = await ac.post(
            "/api/v1/auth/login",
            headers={"X-Client-Type": "mobile"},
            json={"email": P2_CURATOR, "password": "Password123"},
        )
        yield (
            ac,
            {"Authorization": f"Bearer {l_cit.json()['access_token']}"},
            {"Authorization": f"Bearer {l_cm.json()['access_token']}"},
        )

    await _cleanup()
    auth_rate_limiter.reset()
    await mongodb_manager.disconnect()


async def test_browse_search_filter_sort_and_pagination(p2_env):
    client, _cit, _cm = p2_env

    # All seeded sample schemes (12 across 3 domains)
    all_res = await client.get("/api/v1/schemes?page=1&page_size=5&sort_by=title&sort_order=asc")
    assert all_res.status_code == 200
    body = all_res.json()
    assert body["total"] >= 12
    assert len(body["items"]) == 5
    assert body["total_pages"] >= 3
    assert all(item["is_sample_record"] is True for item in body["items"])

    # Scholarship filtering (OBC + max_income + education_level)
    sch = await client.get(
        "/api/v1/schemes?domain=scholarship&state_code=MH&category=OBC"
        "&education_level=undergraduate&max_income=120000"
    )
    assert sch.status_code == 200
    assert sch.json()["total"] >= 1

    # Agriculture search by crop keyword
    agri = await client.get("/api/v1/schemes?domain=agriculture&q=Sugarcane")
    assert agri.status_code == 200
    assert agri.json()["total"] >= 1
    assert "Sugarcane" in agri.json()["items"][0]["crop_categories"]

    # All 6 Citizen Welfare categories exist
    for sub in ("women_child", "youth", "housing", "health", "social_welfare", "citizen_services"):
        w = await client.get(f"/api/v1/schemes?domain=welfare&sub_category={sub}")
        assert w.status_code == 200
        assert w.json()["total"] >= 1, f"Missing welfare category: {sub}"


async def test_deterministic_eligibility_recommendations_saved_and_recently_viewed(p2_env):
    client, cit_headers, _cm = p2_env

    # Update citizen profile with consent
    await client.put(
        "/api/v1/profile",
        headers=cit_headers,
        json={
            "state_code": "MH",
            "district": "Pune",
            "age": 20,
            "gender": "male",
            "education_level": "undergraduate",
            "category": "OBC",
            "annual_family_income": 120000,
            "is_domicile_maharashtra": True,
            "profile_storage_consent": True,
        },
    )

    # Fetch OBC scholarship detail
    detail = await client.get("/api/v1/schemes/sample-mh-post-matric-obc-scholarship")
    assert detail.status_code == 200
    scheme_id = detail.json()["id"]

    # Preliminary eligibility check using saved profile -> eligible
    elig_ok = await client.post(
        f"/api/v1/schemes/{scheme_id}/check-eligibility",
        headers=cit_headers,
    )
    assert elig_ok.status_code == 200
    assert elig_ok.json()["preliminary_eligible"] is True
    assert "not an official government approval" in elig_ok.json()["disclaimer"].lower()

    # Ad-hoc override with income above limit -> not eligible
    elig_fail = await client.post(
        f"/api/v1/schemes/{scheme_id}/check-eligibility",
        headers=cit_headers,
        json={"annual_family_income": 500000},
    )
    assert elig_fail.status_code == 200
    assert elig_fail.json()["preliminary_eligible"] is False

    # Non-AI recommendations
    rec = await client.get("/api/v1/schemes/recommendations", headers=cit_headers)
    assert rec.status_code == 200
    assert len(rec.json()["items"]) >= 1

    # Saved schemes CRUD
    saved = await client.post(
        "/api/v1/saved-schemes",
        headers=cit_headers,
        json={"scheme_id": scheme_id, "status": "saved", "notes": "Collect income cert"},
    )
    assert saved.status_code == 201
    patched = await client.patch(
        f"/api/v1/saved-schemes/{scheme_id}",
        headers=cit_headers,
        json={"status": "in_progress"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "in_progress"

    listed_saved = await client.get("/api/v1/saved-schemes", headers=cit_headers)
    assert listed_saved.json()["total"] == 1

    # Recently viewed tracking
    rv_post = await client.post(f"/api/v1/recently-viewed/{scheme_id}", headers=cit_headers)
    assert rv_post.status_code == 200
    rv_list = await client.get("/api/v1/recently-viewed", headers=cit_headers)
    assert rv_list.status_code == 200
    assert len(rv_list.json()["items"]) == 1

    # Remove saved scheme
    rem = await client.delete(f"/api/v1/saved-schemes/{scheme_id}", headers=cit_headers)
    assert rem.status_code == 200


async def test_scheme_crud_rbac_permissions(p2_env):
    client, cit_headers, cm_headers = p2_env

    payload = {
        "slug": CUSTOM_SLUG,
        "domain": "scholarship",
        "sub_category": "merit",
        "level": "state",
        "state_code": "MH",
        "is_sample_record": True,
        "department": {"en": "Sample Dept", "mr": "नमुना विभाग"},
        "title": {"en": "[SAMPLE] CRUD Test Scholarship", "mr": "[नमुना] चाचणी शिष्यवृत्ती"},
        "summary": {"en": "Sample CRUD record.", "mr": "नमुना नोंद."},
        "official_url": "https://mahadbt.maharashtra.gov.in/",
        "source_verification_status": "verified",
    }

    # Citizen cannot create schemes -> 403
    cit_create = await client.post("/api/v1/schemes", headers=cit_headers, json=payload)
    assert cit_create.status_code == 403

    # Content Manager can create and edit draft, but cannot delete (Admin-only -> 403)
    cm_create = await client.post("/api/v1/schemes", headers=cm_headers, json=payload)
    assert cm_create.status_code == 201
    created_id = cm_create.json()["id"]

    cm_update = await client.put(
        f"/api/v1/schemes/{created_id}",
        headers=cm_headers,
        json={"sub_category": "post_matric"},
    )
    assert cm_update.status_code == 200
    assert cm_update.json()["sub_category"] == "post_matric"

    cm_delete = await client.delete(f"/api/v1/schemes/{created_id}", headers=cm_headers)
    assert cm_delete.status_code == 403
