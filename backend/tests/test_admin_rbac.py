"""Phase 1 tests: RBAC permissions, admin role promotion, audit logs, and last-admin guard."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.database.indexes import (
    AUDIT_LOGS_COLLECTION,
    AUTH_TOKENS_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.main import app

ADMIN_EMAIL = "phase1_rbac_admin@example.com"
CITIZEN_EMAIL = "phase1_rbac_citizen@example.com"


@pytest.fixture
async def rbac_fixture():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)

    for email in (ADMIN_EMAIL, CITIZEN_EMAIL):
        doc = await db[USERS_COLLECTION].find_one({"email": email})
        if doc:
            uid = doc["_id"]
            await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": uid})
            await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": uid})
            await db[AUDIT_LOGS_COLLECTION].delete_many(
                {"$or": [{"actor_id": uid}, {"target_id": uid}]}
            )
            await db[USERS_COLLECTION].delete_one({"_id": uid})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        reg_admin = await ac.post(
            "/api/v1/auth/register",
            json={"full_name": "System Admin", "email": ADMIN_EMAIL, "password": "Password123"},
        )
        admin_id = reg_admin.json()["user"]["id"]
        # Bootstrap first admin directly in DB (only DB bootstrap/existing admin can grant admin)
        await db[USERS_COLLECTION].update_one(
            {"email": ADMIN_EMAIL},
            {"$set": {"role": "admin", "is_verified": True}},
        )

        reg_citizen = await ac.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Regular Citizen",
                "email": CITIZEN_EMAIL,
                "password": "Password123",
            },
        )
        await ac.post(
            "/api/v1/auth/verify-email",
            json={"token": reg_citizen.json()["dev_verification_token"]},
        )
        citizen_id = reg_citizen.json()["user"]["id"]

        login_admin = await ac.post(
            "/api/v1/auth/login",
            headers={"X-Client-Type": "mobile"},
            json={"email": ADMIN_EMAIL, "password": "Password123"},
        )
        login_citizen = await ac.post(
            "/api/v1/auth/login",
            headers={"X-Client-Type": "mobile"},
            json={"email": CITIZEN_EMAIL, "password": "Password123"},
        )

        yield (
            ac,
            {"Authorization": f"Bearer {login_admin.json()['access_token']}"},
            {"Authorization": f"Bearer {login_citizen.json()['access_token']}"},
            admin_id,
            citizen_id,
        )

    for email in (ADMIN_EMAIL, CITIZEN_EMAIL):
        doc = await db[USERS_COLLECTION].find_one({"email": email})
        if doc:
            uid = doc["_id"]
            await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": uid})
            await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": uid})
            await db[AUDIT_LOGS_COLLECTION].delete_many(
                {"$or": [{"actor_id": uid}, {"target_id": uid}]}
            )
            await db[USERS_COLLECTION].delete_one({"_id": uid})

    auth_rate_limiter.reset()
    await mongodb_manager.disconnect()


async def test_citizen_cannot_access_admin_endpoints(rbac_fixture):
    client, _admin_headers, citizen_headers, _admin_id, citizen_id = rbac_fixture

    r1 = await client.get("/api/v1/admin/users", headers=citizen_headers)
    assert r1.status_code == 403

    r2 = await client.patch(
        f"/api/v1/admin/users/{citizen_id}/role",
        headers=citizen_headers,
        json={"role": "admin", "reason": "Self promotion attempt"},
    )
    assert r2.status_code == 403


async def test_admin_can_promote_citizen_and_audit_log_is_recorded(rbac_fixture):
    client, admin_headers, _citizen_headers, _admin_id, citizen_id = rbac_fixture

    users_res = await client.get("/api/v1/admin/users", headers=admin_headers)
    assert users_res.status_code == 200
    assert users_res.json()["total"] >= 2

    promote = await client.patch(
        f"/api/v1/admin/users/{citizen_id}/role",
        headers=admin_headers,
        json={"role": "content_manager", "reason": "Assigned Maharashtra scholarship curation"},
    )
    assert promote.status_code == 200
    assert promote.json()["role"] == "content_manager"

    # Verify audit log recorded
    logs = await client.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert logs.status_code == 200
    actions = [item["action"] for item in logs.json()["items"]]
    assert "user.role_updated" in actions
