"""Phase 1 automated tests: auth, tokens, CSRF, rotation, reuse detection, reset, rate limit."""

from datetime import timedelta

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.core.security import create_access_token
from app.database.indexes import (
    AUTH_TOKENS_COLLECTION,
    CITIZEN_PROFILES_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.main import app

TEST_EMAIL_PREFIX = "phase1_auth_test_"


@pytest.fixture
async def client():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)

    # Clean any prior test records
    existing = await db[USERS_COLLECTION].find(
        {"email": {"$regex": f"^{TEST_EMAIL_PREFIX}"}}
    ).to_list(length=100)
    uids = [u["_id"] for u in existing]
    if uids:
        await db[CITIZEN_PROFILES_COLLECTION].delete_many({"user_id": {"$in": uids}})
        await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": {"$in": uids}})
        await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": {"$in": uids}})
        await db[USERS_COLLECTION].delete_many({"_id": {"$in": uids}})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    existing_after = await db[USERS_COLLECTION].find(
        {"email": {"$regex": f"^{TEST_EMAIL_PREFIX}"}}
    ).to_list(length=100)
    uids_after = [u["_id"] for u in existing_after]
    if uids_after:
        await db[CITIZEN_PROFILES_COLLECTION].delete_many({"user_id": {"$in": uids_after}})
        await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": {"$in": uids_after}})
        await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": {"$in": uids_after}})
        await db[USERS_COLLECTION].delete_many({"_id": {"$in": uids_after}})

    auth_rate_limiter.reset()
    await mongodb_manager.disconnect()


async def test_register_and_reject_role_escalation(client: AsyncClient):
    # Attempting to self-assign admin role must be rejected (422 extra_forbidden)
    bad = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Malicious User",
            "email": f"{TEST_EMAIL_PREFIX}bad@example.com",
            "password": "Password123",
            "role": "admin",
        },
    )
    assert bad.status_code == 422

    # Valid citizen registration
    res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Aarav Patil",
            "email": f"{TEST_EMAIL_PREFIX}citizen1@example.com",
            "password": "Password123",
            "preferred_language": "mr",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["user"]["role"] == "citizen"
    assert data["user"]["is_verified"] is False
    assert data["dev_verification_token"]

    # Verify email using one-time token
    verify = await client.post(
        "/api/v1/auth/verify-email",
        json={"token": data["dev_verification_token"]},
    )
    assert verify.status_code == 200

    # Duplicate registration rejected
    dup = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Aarav Patil",
            "email": f"{TEST_EMAIL_PREFIX}citizen1@example.com",
            "password": "Password123",
        },
    )
    assert dup.status_code == 409


async def test_web_cookie_csrf_refresh_rotation_and_reuse_detection(client: AsyncClient):
    email = f"{TEST_EMAIL_PREFIX}web@example.com"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Meera Joshi", "email": email, "password": "Password123"},
    )
    await client.post(
        "/api/v1/auth/verify-email",
        json={"token": reg.json()["dev_verification_token"]},
    )

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123"},
    )
    assert login.status_code == 200
    body = login.json()
    assert body["access_token"]
    assert body["refresh_token"] is None  # Web uses HttpOnly cookie, not JSON body

    old_refresh = login.cookies.get("refresh_token")
    csrf = login.cookies.get("csrf_token")
    assert old_refresh and csrf

    # Refresh WITHOUT X-CSRF-Token must fail with 403
    no_csrf = await client.post("/api/v1/auth/refresh")
    assert no_csrf.status_code == 403

    # Refresh WITH matching X-CSRF-Token succeeds and rotates refresh_token
    refreshed = await client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": csrf, "Origin": "http://localhost:5173"},
    )
    assert refreshed.status_code == 200
    new_refresh = refreshed.cookies.get("refresh_token")
    new_csrf = refreshed.cookies.get("csrf_token")
    assert new_refresh and new_refresh != old_refresh

    # Replay the OLD revoked refresh token -> reuse detection revokes entire token family!
    client.cookies.set("refresh_token", old_refresh)
    client.cookies.set("csrf_token", new_csrf)
    replay = await client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": new_csrf, "Origin": "http://localhost:5173"},
    )
    assert replay.status_code == 401

    # Even the NEW refresh token in that family is now revoked!
    client.cookies.set("refresh_token", new_refresh)
    client.cookies.set("csrf_token", new_csrf)
    after_replay = await client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": new_csrf, "Origin": "http://localhost:5173"},
    )
    assert after_replay.status_code == 401


async def test_mobile_auth_expired_token_password_reset_and_logout(client: AsyncClient):
    email = f"{TEST_EMAIL_PREFIX}mobile@example.com"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Rohan Deshmukh", "email": email, "password": "Password123"},
    )
    await client.post(
        "/api/v1/auth/verify-email",
        json={"token": reg.json()["dev_verification_token"]},
    )
    user_id = reg.json()["user"]["id"]

    # Expired access token must be rejected with 401
    expired_token, _ = create_access_token(
        user_id=user_id,
        role="citizen",
        settings=get_settings(),
        expires_delta=timedelta(seconds=-5),
    )
    me_expired = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert me_expired.status_code == 401

    # Mobile login returns refresh_token in JSON body
    login = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": email, "password": "Password123"},
    )
    assert login.status_code == 200
    tokens = login.json()
    assert tokens["refresh_token"]

    # /me works with valid access token
    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == email

    # Forgot password + reset password revokes existing mobile refresh token
    forgot = await client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert forgot.status_code == 200
    reset_token = forgot.json()["dev_token"]
    assert reset_token

    reset = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "NewPassword456"},
    )
    assert reset.status_code == 200

    # Old refresh token must fail after password reset
    stale_refresh = await client.post(
        "/api/v1/auth/refresh",
        headers={"X-Client-Type": "mobile"},
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert stale_refresh.status_code == 401

    # Login with new password & logout
    login2 = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": email, "password": "NewPassword456"},
    )
    assert login2.status_code == 200
    rt2 = login2.json()["refresh_token"]

    logout = await client.post(
        "/api/v1/auth/logout",
        headers={"X-Client-Type": "mobile"},
        json={"refresh_token": rt2},
    )
    assert logout.status_code == 200

    after_logout = await client.post(
        "/api/v1/auth/refresh",
        headers={"X-Client-Type": "mobile"},
        json={"refresh_token": rt2},
    )
    assert after_logout.status_code == 401


async def test_auth_rate_limiting_triggers_429(client: AsyncClient):
    auth_rate_limiter.reset()
    settings = get_settings()
    statuses = []
    for _ in range(settings.auth_rate_limit_max_requests + 1):
        r = await client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "nobody@example.com"},
        )
        statuses.append(r.status_code)
    assert 429 in statuses
