"""Authentication service: registration, login, rotating refresh tokens, reset & verification."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.database.indexes import (
    AUTH_TOKENS_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    USERS_COLLECTION,
)
from app.schemas.auth import (
    AuthTokenResponse,
    RegisterRequest,
    RegisterResponse,
    UserPublic,
)
from app.services.email_service import get_email_service


def serialize_user_public(user_doc: dict[str, Any]) -> UserPublic:
    """Convert a MongoDB user document into a safe public response schema."""
    return UserPublic(
        id=str(user_doc["_id"]),
        email=user_doc["email"],
        full_name=user_doc["full_name"],
        role=user_doc["role"],
        preferred_language=user_doc.get("preferred_language", "en"),
        is_active=user_doc.get("is_active", True),
        is_verified=user_doc.get("is_verified", False),
        created_at=user_doc["created_at"],
    )


async def _create_one_time_token(
    db: AsyncDatabase,
    *,
    user_id: ObjectId,
    purpose: str,
    expires_delta: timedelta,
) -> str:
    """Create a hashed single-use token (email verification or password reset)."""
    raw_token = generate_opaque_token(32)
    now = datetime.now(UTC)
    await db[AUTH_TOKENS_COLLECTION].insert_one(
        {
            "user_id": user_id,
            "purpose": purpose,
            "token_hash": hash_token(raw_token),
            "used": False,
            "expires_at": now + expires_delta,
            "created_at": now,
        }
    )
    return raw_token


async def _issue_refresh_token(
    db: AsyncDatabase,
    *,
    user_id: ObjectId,
    client_type: str,
    device_info: str,
    settings: Settings,
    token_family_id: str | None = None,
) -> str:
    raw_refresh = generate_opaque_token(48)
    now = datetime.now(UTC)
    await db[REFRESH_TOKENS_COLLECTION].insert_one(
        {
            "user_id": user_id,
            "token_family_id": token_family_id or uuid.uuid4().hex,
            "token_hash": hash_token(raw_refresh),
            "client_type": client_type,
            "device_info": device_info[:200],
            "revoked": False,
            "replaced_by_hash": None,
            "expires_at": now + timedelta(days=settings.refresh_token_expire_days),
            "created_at": now,
        }
    )
    return raw_refresh


async def register_citizen(
    db: AsyncDatabase,
    payload: RegisterRequest,
    settings: Settings,
) -> RegisterResponse:
    """Register a new citizen account. Role is ALWAYS hardcoded to 'citizen'."""
    email_normalized = payload.email.strip().lower()
    now = datetime.now(UTC)
    user_doc = {
        "email": email_normalized,
        "password_hash": hash_password(payload.password),
        "full_name": payload.full_name.strip(),
        "role": "citizen",
        "preferred_language": payload.preferred_language,
        "is_active": True,
        "is_verified": False,
        "failed_login_attempts": 0,
        "locked_until": None,
        "created_at": now,
        "updated_at": now,
        "last_login_at": None,
    }

    try:
        result = await db[USERS_COLLECTION].insert_one(user_doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    user_doc["_id"] = result.inserted_id

    verify_token = await _create_one_time_token(
        db,
        user_id=result.inserted_id,
        purpose="email_verification",
        expires_delta=timedelta(hours=settings.email_verify_expire_hours),
    )
    await get_email_service(settings).send_verification_email(
        to_email=email_normalized,
        full_name=user_doc["full_name"],
        token=verify_token,
        settings=settings,
    )

    return RegisterResponse(
        message="Registration successful. Please verify your email address.",
        user=serialize_user_public(user_doc),
        dev_verification_token=verify_token if settings.is_dev_or_test else None,
    )


async def authenticate_user(
    db: AsyncDatabase,
    *,
    email: str,
    password: str,
    client_type: str,
    device_info: str,
    settings: Settings,
) -> tuple[AuthTokenResponse, str]:
    """Verify credentials with lockout protection and issue access + refresh tokens."""
    email_normalized = email.strip().lower()
    user = await db[USERS_COLLECTION].find_one({"email": email_normalized})
    now = datetime.now(UTC)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is suspended or inactive.",
        )

    locked_until = user.get("locked_until")
    if locked_until is not None:
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=UTC)
        if locked_until > now:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Account temporarily locked due to repeated failed login attempts.",
            )

    if not verify_password(password, user["password_hash"]):
        attempts = int(user.get("failed_login_attempts", 0)) + 1
        update_fields: dict[str, Any] = {
            "failed_login_attempts": attempts,
            "updated_at": now,
        }
        if attempts >= settings.auth_lockout_max_attempts:
            update_fields["locked_until"] = now + timedelta(minutes=settings.auth_lockout_minutes)
        await db[USERS_COLLECTION].update_one({"_id": user["_id"]}, {"$set": update_fields})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.get("is_verified", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Please verify your email address before signing in. "
                "Check your inbox or request a new verification link."
            ),
        )

    await db[USERS_COLLECTION].update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "failed_login_attempts": 0,
                "locked_until": None,
                "last_login_at": now,
                "updated_at": now,
            }
        },
    )

    access_token, expires_in = create_access_token(
        user_id=str(user["_id"]),
        role=user["role"],
        settings=settings,
    )
    raw_refresh = await _issue_refresh_token(
        db,
        user_id=user["_id"],
        client_type=client_type,
        device_info=device_info,
        settings=settings,
    )

    token_response = AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        refresh_token=raw_refresh if client_type == "mobile" else None,
        user=serialize_user_public(user),
    )
    return token_response, raw_refresh


async def rotate_refresh_token(
    db: AsyncDatabase,
    *,
    raw_refresh_token: str,
    client_type: str,
    device_info: str,
    settings: Settings,
) -> tuple[AuthTokenResponse, str]:
    """Atomically rotate refresh token; revoke entire family on reuse or concurrent replay."""
    token_hash = hash_token(raw_refresh_token)
    now = datetime.now(UTC)

    # Atomic compare-and-swap: only ONE concurrent request can claim an unrevoked, unexpired token
    claimed = await db[REFRESH_TOKENS_COLLECTION].find_one_and_update(
        {
            "token_hash": token_hash,
            "revoked": False,
            "expires_at": {"$gt": now},
        },
        {
            "$set": {
                "revoked": True,
                "revoked_at": now,
            }
        },
    )

    if claimed is None:
        existing = await db[REFRESH_TOKENS_COLLECTION].find_one({"token_hash": token_hash})
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            )

        if existing.get("revoked", False):
            # Reuse or concurrent replay detected -> revoke entire token family immediately
            await db[REFRESH_TOKENS_COLLECTION].update_many(
                {"token_family_id": existing["token_family_id"]},
                {"$set": {"revoked": True}},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=(
                    "Refresh token reuse detected. "
                    "Session has been revoked; please log in again."
                ),
            )

        await db[REFRESH_TOKENS_COLLECTION].update_one(
            {"_id": existing["_id"]},
            {"$set": {"revoked": True}},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired.",
        )

    user = await db[USERS_COLLECTION].find_one({"_id": claimed["user_id"]})
    if user is None or not user.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is no longer active.",
        )

    new_raw_refresh = await _issue_refresh_token(
        db,
        user_id=user["_id"],
        client_type=client_type,
        device_info=device_info,
        settings=settings,
        token_family_id=claimed["token_family_id"],
    )
    await db[REFRESH_TOKENS_COLLECTION].update_one(
        {"_id": claimed["_id"]},
        {"$set": {"replaced_by_hash": hash_token(new_raw_refresh)}},
    )

    access_token, expires_in = create_access_token(
        user_id=str(user["_id"]),
        role=user["role"],
        settings=settings,
    )
    token_response = AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        refresh_token=new_raw_refresh if client_type == "mobile" else None,
        user=serialize_user_public(user),
    )
    return token_response, new_raw_refresh


async def revoke_refresh_session(db: AsyncDatabase, *, raw_refresh_token: str | None) -> None:
    """Revoke the refresh token's entire session family on logout."""
    if not raw_refresh_token:
        return
    existing = await db[REFRESH_TOKENS_COLLECTION].find_one(
        {"token_hash": hash_token(raw_refresh_token)}
    )
    if existing is not None:
        await db[REFRESH_TOKENS_COLLECTION].update_many(
            {"token_family_id": existing["token_family_id"]},
            {"$set": {"revoked": True}},
        )


async def revoke_all_user_sessions(db: AsyncDatabase, *, user_id: ObjectId) -> int:
    """Revoke every active refresh token across all devices/sessions for this user."""
    result = await db[REFRESH_TOKENS_COLLECTION].update_many(
        {"user_id": user_id, "revoked": False},
        {"$set": {"revoked": True}},
    )
    return int(result.modified_count)


async def resend_verification_email(
    db: AsyncDatabase, *, email: str, settings: Settings
) -> str | None:
    """Issue a new email verification token if an unverified active account exists."""
    user = await db[USERS_COLLECTION].find_one({"email": email.strip().lower()})
    if user is None or not user.get("is_active", False) or user.get("is_verified", False):
        return None

    # Invalidate older unused verification tokens for this user
    await db[AUTH_TOKENS_COLLECTION].update_many(
        {"user_id": user["_id"], "purpose": "email_verification", "used": False},
        {"$set": {"used": True}},
    )
    token = await _create_one_time_token(
        db,
        user_id=user["_id"],
        purpose="email_verification",
        expires_delta=timedelta(hours=settings.email_verify_expire_hours),
    )
    await get_email_service(settings).send_verification_email(
        to_email=user["email"],
        full_name=user["full_name"],
        token=token,
        settings=settings,
    )
    return token if settings.is_dev_or_test else None


async def verify_email_token(db: AsyncDatabase, *, raw_token: str) -> None:
    """Consume a valid email verification token and mark the user as verified."""
    now = datetime.now(UTC)
    token_doc = await db[AUTH_TOKENS_COLLECTION].find_one(
        {
            "token_hash": hash_token(raw_token),
            "purpose": "email_verification",
            "used": False,
        }
    )
    if token_doc is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used verification token.",
        )

    expires_at = token_doc["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification token has expired.",
        )

    await db[AUTH_TOKENS_COLLECTION].update_one(
        {"_id": token_doc["_id"]},
        {"$set": {"used": True}},
    )
    await db[USERS_COLLECTION].update_one(
        {"_id": token_doc["user_id"]},
        {"$set": {"is_verified": True, "updated_at": now}},
    )


async def request_password_reset(
    db: AsyncDatabase, *, email: str, settings: Settings
) -> str | None:
    """Create a password reset token if user exists (no email enumeration)."""
    user = await db[USERS_COLLECTION].find_one({"email": email.strip().lower()})
    if user is None or not user.get("is_active", False):
        return None

    reset_token = await _create_one_time_token(
        db,
        user_id=user["_id"],
        purpose="password_reset",
        expires_delta=timedelta(minutes=settings.password_reset_expire_minutes),
    )
    await get_email_service(settings).send_password_reset_email(
        to_email=user["email"],
        full_name=user["full_name"],
        token=reset_token,
        settings=settings,
    )
    return reset_token if settings.is_dev_or_test else None


async def reset_password_with_token(
    db: AsyncDatabase, *, raw_token: str, new_password: str
) -> None:
    """Validate reset token, update password hash, and revoke all active refresh sessions."""
    now = datetime.now(UTC)
    token_doc = await db[AUTH_TOKENS_COLLECTION].find_one(
        {
            "token_hash": hash_token(raw_token),
            "purpose": "password_reset",
            "used": False,
        }
    )
    if token_doc is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used password reset token.",
        )

    expires_at = token_doc["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired.",
        )

    await db[AUTH_TOKENS_COLLECTION].update_one(
        {"_id": token_doc["_id"]},
        {"$set": {"used": True}},
    )
    await db[USERS_COLLECTION].update_one(
        {"_id": token_doc["user_id"]},
        {
            "$set": {
                "password_hash": hash_password(new_password),
                "failed_login_attempts": 0,
                "locked_until": None,
                "updated_at": now,
            }
        },
    )
    # Revoke all active refresh tokens so stolen sessions cannot persist after password reset
    await db[REFRESH_TOKENS_COLLECTION].update_many(
        {"user_id": token_doc["user_id"]},
        {"$set": {"revoked": True}},
    )
