r"""Secure initial-admin bootstrap CLI for CivicMind AI.

Usage (PowerShell, from backend/):
    $env:BOOTSTRAP_ADMIN_EMAIL = "admin@civicmind.local"
    $env:BOOTSTRAP_ADMIN_NAME = "Initial Administrator"
    $env:BOOTSTRAP_ADMIN_PASSWORD = "StrongPassword123"
    .\.venv\Scripts\python.exe -m app.cli.bootstrap_admin

If environment variables are not set, the script prompts interactively with hidden password input.
"""

import asyncio
import getpass
import os
import sys
from datetime import UTC, datetime

from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.indexes import USERS_COLLECTION, ensure_indexes
from app.database.mongodb import mongodb_manager
from app.schemas.auth import _validate_strong_password
from app.services.audit_service import record_audit_log


async def bootstrap_initial_admin(
    db: AsyncDatabase,
    *,
    email: str,
    full_name: str,
    password: str,
) -> dict[str, str]:
    """Create the initial verified admin account if no active admin exists yet."""
    active_admin_count = await db[USERS_COLLECTION].count_documents(
        {"role": "admin", "is_active": True}
    )
    if active_admin_count > 0:
        raise RuntimeError(
            "An active administrator already exists. Use an existing admin account "
            "via PATCH /api/v1/admin/users/{id}/role to promote additional admins."
        )

    _validate_strong_password(password)
    normalized_email = email.strip().lower()
    cleaned_name = full_name.strip()
    if len(cleaned_name) < 2:
        raise ValueError("Admin full name must be at least 2 characters.")

    existing = await db[USERS_COLLECTION].find_one({"email": normalized_email})
    if existing is not None:
        raise ValueError(f"A user with email '{normalized_email}' already exists.")

    now = datetime.now(UTC)
    result = await db[USERS_COLLECTION].insert_one(
        {
            "email": normalized_email,
            "password_hash": hash_password(password),
            "full_name": cleaned_name,
            "role": "admin",
            "preferred_language": "en",
            "is_active": True,
            "is_verified": True,
            "failed_login_attempts": 0,
            "locked_until": None,
            "created_at": now,
            "updated_at": now,
            "last_login_at": None,
        }
    )

    await record_audit_log(
        db,
        actor_id=result.inserted_id,
        actor_role="admin",
        action="system.bootstrap_admin",
        target_collection=USERS_COLLECTION,
        target_id=result.inserted_id,
        reason="Initial administrator account bootstrap via CLI",
        changes_summary=f"Created initial admin account for {normalized_email}",
    )

    return {"id": str(result.inserted_id), "email": normalized_email, "role": "admin"}


async def _run_cli() -> int:
    settings = get_settings()
    connected = await mongodb_manager.connect(settings)
    if not connected:
        print("ERROR: Could not connect to MongoDB. Check MONGODB_URI.", file=sys.stderr)
        return 1

    try:
        db = mongodb_manager.get_database()
        await ensure_indexes(db)

        email = os.getenv("BOOTSTRAP_ADMIN_EMAIL") or input("Initial Admin Email: ").strip()
        full_name = os.getenv("BOOTSTRAP_ADMIN_NAME") or input("Initial Admin Full Name: ").strip()
        password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD") or getpass.getpass(
            "Initial Admin Password: "
        )

        created = await bootstrap_initial_admin(
            db, email=email, full_name=full_name, password=password
        )
        print(
            f"Initial administrator created successfully: "
            f"{created['email']} (id={created['id']})"
        )
        return 0
    except (RuntimeError, ValueError) as exc:
        print(f"Bootstrap aborted: {exc}", file=sys.stderr)
        return 1
    finally:
        await mongodb_manager.disconnect()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(_run_cli()))
