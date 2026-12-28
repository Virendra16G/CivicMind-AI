"""Citizen profile, explicit consent, data export, and account deletion service."""

from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.security import verify_password
from app.database.indexes import (
    AUTH_TOKENS_COLLECTION,
    CHAT_MESSAGES_COLLECTION,
    CHAT_SESSIONS_COLLECTION,
    CITIZEN_PROFILES_COLLECTION,
    RECENTLY_VIEWED_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    SAVED_SCHEMES_COLLECTION,
    USERS_COLLECTION,
)
from app.schemas.profile import (
    ConsentRecord,
    ConsentUpdateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    UserExportResponse,
)

SENSITIVE_PROFILE_FIELDS = ("category", "annual_family_income", "has_disability", "is_bpl")


def _build_profile_response(
    user_doc: dict[str, Any], profile_doc: dict[str, Any] | None
) -> ProfileResponse:
    consent_raw = (profile_doc or {}).get("consent") or {}
    consent = ConsentRecord(
        policy_version=consent_raw.get("policy_version", "1.0"),
        profile_storage_consent=bool(consent_raw.get("profile_storage_consent", False)),
        profile_storage_consented_at=consent_raw.get("profile_storage_consented_at"),
        ai_context_consent=bool(consent_raw.get("ai_context_consent", False)),
        ai_context_consented_at=consent_raw.get("ai_context_consented_at"),
    )
    return ProfileResponse(
        user_id=str(user_doc["_id"]),
        full_name=user_doc["full_name"],
        email=user_doc["email"],
        mobile_number=(profile_doc or {}).get("mobile_number"),
        state_code=(profile_doc or {}).get("state_code", "MH"),
        district=(profile_doc or {}).get("district"),
        taluka=(profile_doc or {}).get("taluka"),
        area_type=(profile_doc or {}).get("area_type"),
        preferred_language=user_doc.get("preferred_language", "en"),
        age=(profile_doc or {}).get("age"),
        gender=(profile_doc or {}).get("gender"),
        education_level=(profile_doc or {}).get("education_level"),
        occupation=(profile_doc or {}).get("occupation"),
        is_farmer=(profile_doc or {}).get("is_farmer"),
        land_holding_acres=(profile_doc or {}).get("land_holding_acres"),
        is_domicile_maharashtra=(profile_doc or {}).get("is_domicile_maharashtra"),
        category=(profile_doc or {}).get("category"),
        annual_family_income=(profile_doc or {}).get("annual_family_income"),
        has_disability=(profile_doc or {}).get("has_disability"),
        is_bpl=(profile_doc or {}).get("is_bpl"),
        consent=consent,
        updated_at=(profile_doc or {}).get("updated_at") or user_doc.get("updated_at"),
    )


async def get_user_profile(
    db: AsyncDatabase, user_doc: dict[str, Any]
) -> ProfileResponse:
    """Return the authenticated user's own profile."""
    profile_doc = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]})
    return _build_profile_response(user_doc, profile_doc)


async def upsert_user_profile(
    db: AsyncDatabase,
    user_doc: dict[str, Any],
    payload: ProfileUpdateRequest,
) -> ProfileResponse:
    """Update basic profile and optional eligibility fields with explicit consent checks."""
    now = datetime.now(UTC)
    existing = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]}) or {}
    existing_consent = existing.get("consent") or {}

    storage_consent = (
        payload.profile_storage_consent
        if payload.profile_storage_consent is not None
        else bool(existing_consent.get("profile_storage_consent", False))
    )
    ai_consent = (
        payload.ai_context_consent
        if payload.ai_context_consent is not None
        else bool(existing_consent.get("ai_context_consent", False))
    )

    # Check if caller is trying to store sensitive socio-economic fields without consent
    providing_sensitive = any(
        getattr(payload, field) is not None for field in SENSITIVE_PROFILE_FIELDS
    )
    if providing_sensitive and not storage_consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Explicit profile_storage_consent is required before saving sensitive "
                "eligibility attributes (category, income, disability, or BPL status)."
            ),
        )

    consent_doc = {
        "policy_version": "1.0",
        "profile_storage_consent": storage_consent,
        "profile_storage_consented_at": (
            now
            if payload.profile_storage_consent is True
            else (
                None
                if payload.profile_storage_consent is False
                else existing_consent.get("profile_storage_consented_at")
            )
        ),
        "ai_context_consent": ai_consent,
        "ai_context_consented_at": (
            now
            if payload.ai_context_consent is True
            else (
                None
                if payload.ai_context_consent is False
                else existing_consent.get("ai_context_consented_at")
            )
        ),
    }

    profile_fields: dict[str, Any] = {
        "user_id": user_doc["_id"],
        "mobile_number": payload.mobile_number,
        "state_code": payload.state_code,
        "district": payload.district.strip() if payload.district else None,
        "taluka": payload.taluka.strip() if payload.taluka else None,
        "area_type": payload.area_type,
        "age": payload.age,
        "gender": payload.gender,
        "education_level": payload.education_level,
        "occupation": payload.occupation.strip() if payload.occupation else None,
        "is_farmer": payload.is_farmer,
        "land_holding_acres": payload.land_holding_acres,
        "is_domicile_maharashtra": payload.is_domicile_maharashtra,
        "consent": consent_doc,
        "updated_at": now,
    }

    if storage_consent:
        profile_fields["category"] = payload.category
        profile_fields["annual_family_income"] = payload.annual_family_income
        profile_fields["has_disability"] = payload.has_disability
        profile_fields["is_bpl"] = payload.is_bpl
    else:
        # If consent is withdrawn or not given, clear sensitive fields immediately
        for field in SENSITIVE_PROFILE_FIELDS:
            profile_fields[field] = None

    await db[CITIZEN_PROFILES_COLLECTION].update_one(
        {"user_id": user_doc["_id"]},
        {"$set": profile_fields},
        upsert=True,
    )

    user_updates: dict[str, Any] = {"updated_at": now}
    if payload.full_name is not None:
        user_updates["full_name"] = payload.full_name.strip()
    if payload.preferred_language is not None:
        user_updates["preferred_language"] = payload.preferred_language

    await db[USERS_COLLECTION].update_one({"_id": user_doc["_id"]}, {"$set": user_updates})
    updated_user = await db[USERS_COLLECTION].find_one({"_id": user_doc["_id"]})
    updated_profile = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]})
    return _build_profile_response(updated_user or user_doc, updated_profile)


async def update_user_consent(
    db: AsyncDatabase,
    user_doc: dict[str, Any],
    payload: ConsentUpdateRequest,
) -> ProfileResponse:
    """Grant or withdraw consent; withdrawing storage consent clears sensitive attributes."""
    now = datetime.now(UTC)
    existing = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]}) or {}
    existing_consent = existing.get("consent") or {}

    storage_consent = (
        payload.profile_storage_consent
        if payload.profile_storage_consent is not None
        else bool(existing_consent.get("profile_storage_consent", False))
    )
    ai_consent = (
        payload.ai_context_consent
        if payload.ai_context_consent is not None
        else bool(existing_consent.get("ai_context_consent", False))
    )

    updates: dict[str, Any] = {
        "consent": {
            "policy_version": "1.0",
            "profile_storage_consent": storage_consent,
            "profile_storage_consented_at": (
                now
                if payload.profile_storage_consent is True
                else (
                    None
                    if payload.profile_storage_consent is False
                    else existing_consent.get("profile_storage_consented_at")
                )
            ),
            "ai_context_consent": ai_consent,
            "ai_context_consented_at": (
                now
                if payload.ai_context_consent is True
                else (
                    None
                    if payload.ai_context_consent is False
                    else existing_consent.get("ai_context_consented_at")
                )
            ),
        },
        "updated_at": now,
    }
    if not storage_consent:
        for field in SENSITIVE_PROFILE_FIELDS:
            updates[field] = None

    await db[CITIZEN_PROFILES_COLLECTION].update_one(
        {"user_id": user_doc["_id"]},
        {"$set": updates, "$setOnInsert": {"state_code": "MH"}},
        upsert=True,
    )
    updated_profile = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]})
    return _build_profile_response(user_doc, updated_profile)


async def update_user_language(
    db: AsyncDatabase, user_doc: dict[str, Any], preferred_language: str
) -> ProfileResponse:
    now = datetime.now(UTC)
    await db[USERS_COLLECTION].update_one(
        {"_id": user_doc["_id"]},
        {"$set": {"preferred_language": preferred_language, "updated_at": now}},
    )
    updated_user = await db[USERS_COLLECTION].find_one({"_id": user_doc["_id"]})
    profile_doc = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]})
    return _build_profile_response(updated_user or user_doc, profile_doc)


async def export_user_data(
    db: AsyncDatabase, user_doc: dict[str, Any]
) -> UserExportResponse:
    """Export the citizen's stored personal account and profile data."""
    profile_doc = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]})
    clean_account = {
        "id": str(user_doc["_id"]),
        "email": user_doc["email"],
        "full_name": user_doc["full_name"],
        "role": user_doc["role"],
        "preferred_language": user_doc.get("preferred_language", "en"),
        "is_verified": user_doc.get("is_verified", False),
        "created_at": user_doc["created_at"].isoformat() if user_doc.get("created_at") else None,
    }
    clean_profile: dict[str, Any] | None = None
    if profile_doc is not None:
        clean_profile = {
            k: (str(v) if k in {"_id", "user_id"} else v)
            for k, v in profile_doc.items()
            if k != "_id"
        }
    return UserExportResponse(
        exported_at=datetime.now(UTC),
        account=clean_account,
        profile=clean_profile,
    )


async def delete_user_account(
    db: AsyncDatabase, user_doc: dict[str, Any], password: str
) -> None:
    """Password-confirmed cascading deletion of the user's account and personal records."""
    if not verify_password(password, user_doc["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Password confirmation failed.",
        )

    if user_doc.get("role") == "admin":
        active_admins = await db[USERS_COLLECTION].count_documents(
            {"role": "admin", "is_active": True}
        )
        if active_admins <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete the last active administrator account.",
            )

    uid = user_doc["_id"]
    await db[CITIZEN_PROFILES_COLLECTION].delete_many({"user_id": uid})
    await db[SAVED_SCHEMES_COLLECTION].delete_many({"user_id": uid})
    await db[RECENTLY_VIEWED_COLLECTION].delete_many({"user_id": uid})
    await db[CHAT_MESSAGES_COLLECTION].delete_many({"user_id": uid})
    await db[CHAT_SESSIONS_COLLECTION].delete_many({"user_id": uid})
    await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": uid})
    await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": uid})
    await db[USERS_COLLECTION].delete_one({"_id": uid})
