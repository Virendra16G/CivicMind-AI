"""Automated tests for Phase 1 Final Corrections:
1. Unverified users cannot log in (403 with clear verification message).
2. Mobile email verification & resend-verification flow.
3. Concurrency-safe refresh-token rotation (at most one successor token created).
"""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.database.indexes import (
    AUTH_TOKENS_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.main import app

CORR_PREFIX = "phase1_corr_"


@pytest.fixture
async def corr_env():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)

    async def _cleanup():
        users = await db[USERS_COLLECTION].find(
            {"email": {"$regex": f"^{CORR_PREFIX}"}}
        ).to_list(length=50)
        uids = [u["_id"] for u in users]
        if uids:
            await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": {"$in": uids}})
            await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": {"$in": uids}})
            await db[USERS_COLLECTION].delete_many({"_id": {"$in": uids}})

    await _cleanup()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac, db
    await _cleanup()
    auth_rate_limiter.reset()
    await mongodb_manager.disconnect()


async def test_unverified_user_cannot_login_until_email_verified(corr_env):
    client, _db = corr_env
    email = f"{CORR_PREFIX}unverified@example.com"

    reg = await client.post(
        "/api/v1/auth/register",
        headers={"X-Client-Type": "mobile"},
        json={"full_name": "Unverified Citizen", "email": email, "password": "Password123"},
    )
    assert reg.status_code == 201
    first_token = reg.json()["dev_verification_token"]

    # Login before email verification must be blocked with 403 and clear message
    blocked = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": email, "password": "Password123"},
    )
    assert blocked.status_code == 403
    assert "verify your email" in blocked.json()["error"]["message"].lower()

    # Mobile resend-verification invalidates older token and issues a fresh token
    resend = await client.post(
        "/api/v1/auth/resend-verification",
        headers={"X-Client-Type": "mobile"},
        json={"email": email},
    )
    assert resend.status_code == 200
    fresh_token = resend.json()["dev_token"]
    assert fresh_token and fresh_token != first_token

    # Old token should no longer work
    old_try = await client.post("/api/v1/auth/verify-email", json={"token": first_token})
    assert old_try.status_code == 400

    # Fresh token verifies email
    verified = await client.post("/api/v1/auth/verify-email", json={"token": fresh_token})
    assert verified.status_code == 200

    # Login now succeeds
    allowed = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": email, "password": "Password123"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["access_token"]
    assert allowed.json()["user"]["is_verified"] is True


async def test_concurrent_refresh_rotation_creates_at_most_one_successor(corr_env):
    client, db = corr_env
    email = f"{CORR_PREFIX}race@example.com"

    reg = await client.post(
        "/api/v1/auth/register",
        headers={"X-Client-Type": "mobile"},
        json={"full_name": "Concurrency Citizen", "email": email, "password": "Password123"},
    )
    verify_tok = reg.json()["dev_verification_token"]
    await client.post("/api/v1/auth/verify-email", json={"token": verify_tok})

    login = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": email, "password": "Password123"},
    )
    assert login.status_code == 200
    initial_refresh = login.json()["refresh_token"]

    # Fire 5 simultaneous refresh requests with the exact same refresh token
    auth_rate_limiter.reset()
    responses = await asyncio.gather(
        *[
            client.post(
                "/api/v1/auth/refresh",
                headers={"X-Client-Type": "mobile"},
                json={"refresh_token": initial_refresh},
            )
            for _ in range(5)
        ]
    )

    statuses = [r.status_code for r in responses]
    # Atomic find_one_and_update guarantees AT MOST ONE request wins the rotation
    assert statuses.count(200) == 1
    assert statuses.count(401) == 4

    # Verify DB never created multiple successor tokens (initial + 1 successor = 2 total)
    user = await db[USERS_COLLECTION].find_one({"email": email})
    assert user is not None
    token_count = await db[REFRESH_TOKENS_COLLECTION].count_documents({"user_id": user["_id"]})
    assert token_count == 2
