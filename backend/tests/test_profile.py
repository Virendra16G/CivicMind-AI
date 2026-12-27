"""Phase 1 automated tests: citizen profile, explicit consent, PII rejection, export & delete."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.database.indexes import (
    AUTH_TOKENS_COLLECTION,
    CITIZEN_PROFILES_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.main import app

TEST_EMAIL = "phase1_profile_test@example.com"


@pytest.fixture
async def auth_client():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)

    old = await db[USERS_COLLECTION].find_one({"email": TEST_EMAIL})
    if old:
        uid = old["_id"]
        await db[CITIZEN_PROFILES_COLLECTION].delete_many({"user_id": uid})
        await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": uid})
        await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": uid})
        await db[USERS_COLLECTION].delete_one({"_id": uid})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        reg = await ac.post(
            "/api/v1/auth/register",
            json={"full_name": "Sneha Kulkarni", "email": TEST_EMAIL, "password": "Password123"},
        )
        await ac.post(
            "/api/v1/auth/verify-email",
            json={"token": reg.json()["dev_verification_token"]},
        )
        login = await ac.post(
            "/api/v1/auth/login",
            headers={"X-Client-Type": "mobile"},
            json={"email": TEST_EMAIL, "password": "Password123"},
        )
        token = login.json()["access_token"]
        yield ac, {"Authorization": f"Bearer {token}"}

    after = await db[USERS_COLLECTION].find_one({"email": TEST_EMAIL})
    if after:
        uid = after["_id"]
        await db[CITIZEN_PROFILES_COLLECTION].delete_many({"user_id": uid})
        await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": uid})
        await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": uid})
        await db[USERS_COLLECTION].delete_one({"_id": uid})

    auth_rate_limiter.reset()
    await mongodb_manager.disconnect()


async def test_profile_requires_auth_and_rejects_aadhaar_field(auth_client):
    client, headers = auth_client

    unauth = await client.get("/api/v1/profile")
    assert unauth.status_code == 401

    aadhaar_attempt = await client.put(
        "/api/v1/profile",
        headers=headers,
        json={"state_code": "MH", "aadhaar_number": "1234-5678-9012"},
    )
    assert aadhaar_attempt.status_code == 422


async def test_sensitive_fields_require_explicit_consent_and_export_delete(auth_client):
    client, headers = auth_client

    # Attempting to save category/income without consent fails with 400
    no_consent = await client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "state_code": "MH",
            "district": "Pune",
            "category": "OBC",
            "annual_family_income": 200000,
            "profile_storage_consent": False,
        },
    )
    assert no_consent.status_code == 400

    # Saving with explicit consent succeeds
    with_consent = await client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "full_name": "Sneha Kulkarni",
            "mobile_number": "9876543210",
            "state_code": "MH",
            "district": "Pune",
            "preferred_language": "mr",
            "category": "OBC",
            "annual_family_income": 200000,
            "profile_storage_consent": True,
            "ai_context_consent": False,
        },
    )
    assert with_consent.status_code == 200
    data = with_consent.json()
    assert data["district"] == "Pune"
    assert data["category"] == "OBC"
    assert data["consent"]["profile_storage_consent"] is True
    assert data["consent"]["ai_context_consent"] is False

    # Export personal data
    exported = await client.get("/api/v1/users/me/export", headers=headers)
    assert exported.status_code == 200
    assert exported.json()["account"]["email"] == TEST_EMAIL
    assert exported.json()["profile"]["district"] == "Pune"

    # Withdrawing consent clears sensitive fields
    withdrawn = await client.patch(
        "/api/v1/profile/consent",
        headers=headers,
        json={"profile_storage_consent": False},
    )
    assert withdrawn.status_code == 200
    assert withdrawn.json()["category"] is None
    assert withdrawn.json()["annual_family_income"] is None

    # Cascade account deletion requires password confirmation
    bad_del = await client.request(
        "DELETE",
        "/api/v1/users/me",
        headers=headers,
        json={"password": "WrongPassword1"},
    )
    assert bad_del.status_code == 401

    good_del = await client.request(
        "DELETE",
        "/api/v1/users/me",
        headers=headers,
        json={"password": "Password123"},
    )
    assert good_del.status_code == 200

    # Deleted account can no longer access protected routes
    after_del = await client.get("/api/v1/profile", headers=headers)
    assert after_del.status_code == 401
