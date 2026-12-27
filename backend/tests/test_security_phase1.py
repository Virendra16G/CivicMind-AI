"""Additional Phase 1 security tests: CSRF, IDOR, token expiry/reuse, logout-all, cleanup."""

from datetime import UTC, datetime, timedelta

import pytest
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from app.cli.bootstrap_admin import bootstrap_initial_admin
from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.core.security import hash_token
from app.database.indexes import (
    AUDIT_LOGS_COLLECTION,
    AUTH_TOKENS_COLLECTION,
    CITIZEN_PROFILES_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.main import app

SEC_PREFIX = "phase1_sec_"


@pytest.fixture
async def sec_env():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)

    async def _cleanup():
        users = await db[USERS_COLLECTION].find(
            {"email": {"$regex": f"^{SEC_PREFIX}"}}
        ).to_list(length=100)
        uids = [u["_id"] for u in users]
        if uids:
            await db[CITIZEN_PROFILES_COLLECTION].delete_many({"user_id": {"$in": uids}})
            await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": {"$in": uids}})
            await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": {"$in": uids}})
            await db[AUDIT_LOGS_COLLECTION].delete_many(
                {"$or": [{"actor_id": {"$in": uids}}, {"target_id": {"$in": uids}}]}
            )
            await db[USERS_COLLECTION].delete_many({"_id": {"$in": uids}})

    await _cleanup()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac, db
    await _cleanup()
    auth_rate_limiter.reset()
    await mongodb_manager.disconnect()


async def test_csrf_rejects_mismatched_token_and_disallowed_origin(sec_env):
    client, _db = sec_env
    email = f"{SEC_PREFIX}csrf@example.com"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "CSRF User", "email": email, "password": "Password123"},
    )
    await client.post(
        "/api/v1/auth/verify-email",
        json={"token": reg.json()["dev_verification_token"]},
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123"},
    )
    csrf = login.cookies.get("csrf_token")
    assert csrf

    # Mismatched CSRF header -> 403
    bad_csrf = await client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": "wrong-csrf-token", "Origin": "http://localhost:5173"},
    )
    assert bad_csrf.status_code == 403

    # Disallowed Origin -> 403
    bad_origin = await client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": csrf, "Origin": "https://evil.example.com"},
    )
    assert bad_origin.status_code == 403


async def test_content_manager_cannot_promote_and_last_admin_cannot_be_demoted(sec_env):
    client, db = sec_env
    cm_email = f"{SEC_PREFIX}cm@example.com"
    admin_email = f"{SEC_PREFIX}onlyadmin@example.com"

    reg_cm = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Content Manager", "email": cm_email, "password": "Password123"},
    )
    cm_id = reg_cm.json()["user"]["id"]
    await db[USERS_COLLECTION].update_one(
        {"_id": ObjectId(cm_id)}, {"$set": {"role": "content_manager", "is_verified": True}}
    )

    login_cm = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": cm_email, "password": "Password123"},
    )
    cm_headers = {"Authorization": f"Bearer {login_cm.json()['access_token']}"}

    # Content Manager cannot promote anyone to admin -> 403
    promo = await client.patch(
        f"/api/v1/admin/users/{cm_id}/role",
        headers=cm_headers,
        json={"role": "admin", "reason": "Unauthorized escalation attempt"},
    )
    assert promo.status_code == 403

    # Verify last-admin guard when only 1 active admin exists
    existing_admins = await db[USERS_COLLECTION].count_documents(
        {"role": "admin", "is_active": True}
    )
    if existing_admins == 0:
        created = await bootstrap_initial_admin(
            db, email=admin_email, full_name="Only Admin", password="Password123"
        )
        # Second bootstrap call must fail cleanly
        with pytest.raises(RuntimeError):
            await bootstrap_initial_admin(
                db,
                email=f"{SEC_PREFIX}secondadmin@example.com",
                full_name="Second Admin",
                password="Password123",
            )

        login_admin = await client.post(
            "/api/v1/auth/login",
            headers={"X-Client-Type": "mobile"},
            json={"email": admin_email, "password": "Password123"},
        )
        admin_headers = {"Authorization": f"Bearer {login_admin.json()['access_token']}"}
        demote = await client.patch(
            f"/api/v1/admin/users/{created['id']}/role",
            headers=admin_headers,
            json={"role": "citizen", "reason": "Attempt to demote last admin"},
        )
        assert demote.status_code == 400


async def test_idor_isolation_between_two_citizens(sec_env):
    client, _db = sec_env
    email_a = f"{SEC_PREFIX}usera@example.com"
    email_b = f"{SEC_PREFIX}userb@example.com"

    reg_a = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Citizen A", "email": email_a, "password": "Password123"},
    )
    await client.post(
        "/api/v1/auth/verify-email",
        json={"token": reg_a.json()["dev_verification_token"]},
    )
    reg_b = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Citizen B", "email": email_b, "password": "Password123"},
    )
    await client.post(
        "/api/v1/auth/verify-email",
        json={"token": reg_b.json()["dev_verification_token"]},
    )
    user_b_id = reg_b.json()["user"]["id"]

    login_a = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": email_a, "password": "Password123"},
    )
    login_b = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": email_b, "password": "Password123"},
    )
    headers_a = {"Authorization": f"Bearer {login_a.json()['access_token']}"}
    headers_b = {"Authorization": f"Bearer {login_b.json()['access_token']}"}

    # User B saves private district & income
    await client.put(
        "/api/v1/profile",
        headers=headers_b,
        json={
            "state_code": "MH",
            "district": "Nagpur",
            "category": "SC",
            "annual_family_income": 120000,
            "profile_storage_consent": True,
        },
    )

    # User A attempting to inject User B's user_id into PUT /profile is rejected (422)
    idor_attempt = await client.put(
        "/api/v1/profile",
        headers=headers_a,
        json={"user_id": user_b_id, "state_code": "MH", "district": "Tampered"},
    )
    assert idor_attempt.status_code == 422

    # User A's profile & export only contain User A's data (never User B's)
    prof_a = await client.get("/api/v1/profile", headers=headers_a)
    assert prof_a.status_code == 200
    assert prof_a.json()["email"] == email_a
    assert prof_a.json()["district"] is None

    # User B's profile remains completely untouched
    prof_b = await client.get("/api/v1/profile", headers=headers_b)
    assert prof_b.json()["district"] == "Nagpur"


async def test_verification_and_reset_token_reuse_and_expiration(sec_env):
    client, db = sec_env
    email = f"{SEC_PREFIX}tokens@example.com"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Token User", "email": email, "password": "Password123"},
    )
    verify_tok = reg.json()["dev_verification_token"]

    # First verification succeeds; reuse must fail with 400
    v1 = await client.post("/api/v1/auth/verify-email", json={"token": verify_tok})
    assert v1.status_code == 200
    v2 = await client.post("/api/v1/auth/verify-email", json={"token": verify_tok})
    assert v2.status_code == 400

    # Expired verification token must fail with 400
    expired_raw = "expired_verify_token_1234567890"
    await db[AUTH_TOKENS_COLLECTION].insert_one(
        {
            "user_id": ObjectId(reg.json()["user"]["id"]),
            "purpose": "email_verification",
            "token_hash": hash_token(expired_raw),
            "used": False,
            "expires_at": datetime.now(UTC) - timedelta(minutes=5),
            "created_at": datetime.now(UTC) - timedelta(hours=25),
        }
    )
    v_exp = await client.post("/api/v1/auth/verify-email", json={"token": expired_raw})
    assert v_exp.status_code == 400

    # Password reset token: first use succeeds, second reuse fails with 400
    forgot = await client.post("/api/v1/auth/forgot-password", json={"email": email})
    reset_tok = forgot.json()["dev_token"]
    r1 = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_tok, "new_password": "ResetPass123"},
    )
    assert r1.status_code == 200
    r2 = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_tok, "new_password": "ResetPass456"},
    )
    assert r2.status_code == 400

    # Expired password reset token must fail with 400
    expired_reset = "expired_reset_token_1234567890"
    await db[AUTH_TOKENS_COLLECTION].insert_one(
        {
            "user_id": ObjectId(reg.json()["user"]["id"]),
            "purpose": "password_reset",
            "token_hash": hash_token(expired_reset),
            "used": False,
            "expires_at": datetime.now(UTC) - timedelta(minutes=5),
            "created_at": datetime.now(UTC) - timedelta(hours=1),
        }
    )
    r_exp = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": expired_reset, "new_password": "AnotherPass123"},
    )
    assert r_exp.status_code == 400


async def test_logout_all_sessions_and_full_account_deletion_cleanup(sec_env):
    client, db = sec_env
    email = f"{SEC_PREFIX}sessions@example.com"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Session User", "email": email, "password": "Password123"},
    )
    await client.post(
        "/api/v1/auth/verify-email",
        json={"token": reg.json()["dev_verification_token"]},
    )
    uid = ObjectId(reg.json()["user"]["id"])

    # Create two independent sessions (Mobile session 1 + Mobile session 2)
    s1 = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": email, "password": "Password123"},
    )
    s2 = await client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": email, "password": "Password123"},
    )
    access1 = s1.json()["access_token"]
    rt1 = s1.json()["refresh_token"]
    rt2 = s2.json()["refresh_token"]

    # Logout-all revokes BOTH sessions
    lo_all = await client.post(
        "/api/v1/auth/logout-all",
        headers={"Authorization": f"Bearer {access1}", "X-Client-Type": "mobile"},
    )
    assert lo_all.status_code == 200

    for rt in (rt1, rt2):
        check = await client.post(
            "/api/v1/auth/refresh",
            headers={"X-Client-Type": "mobile"},
            json={"refresh_token": rt},
        )
        assert check.status_code == 401

    # Save a profile, then delete account and verify ZERO documents remain in MongoDB
    await client.put(
        "/api/v1/profile",
        headers={"Authorization": f"Bearer {access1}"},
        json={"state_code": "MH", "district": "Nashik"},
    )
    del_res = await client.request(
        "DELETE",
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access1}"},
        json={"password": "Password123"},
    )
    assert del_res.status_code == 200

    assert await db[USERS_COLLECTION].count_documents({"_id": uid}) == 0
    assert await db[CITIZEN_PROFILES_COLLECTION].count_documents({"user_id": uid}) == 0
    assert await db[REFRESH_TOKENS_COLLECTION].count_documents({"user_id": uid}) == 0
    assert await db[AUTH_TOKENS_COLLECTION].count_documents({"user_id": uid}) == 0
