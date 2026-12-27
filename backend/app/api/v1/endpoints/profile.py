"""Citizen profile, consent, data export, and account deletion endpoints."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response

from app.api.deps import get_current_user
from app.core.config import Settings, get_settings
from app.core.csrf import clear_auth_cookies
from app.database.mongodb import mongodb_manager
from app.schemas.auth import MessageResponse
from app.schemas.profile import (
    AccountDeleteRequest,
    ConsentUpdateRequest,
    LanguageUpdateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    UserExportResponse,
)
from app.services.profile_service import (
    delete_user_account,
    export_user_data,
    get_user_profile,
    update_user_consent,
    update_user_language,
    upsert_user_profile,
)

router = APIRouter(tags=["Citizen Profile & Privacy"])
CurrentUserDep = Annotated[dict[str, Any], Depends(get_current_user)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.get("/profile", response_model=ProfileResponse)
async def read_profile(current_user: CurrentUserDep) -> ProfileResponse:
    db = mongodb_manager.get_database()
    return await get_user_profile(db, current_user)


@router.put("/profile", response_model=ProfileResponse)
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: CurrentUserDep,
) -> ProfileResponse:
    db = mongodb_manager.get_database()
    return await upsert_user_profile(db, current_user, payload)


@router.patch("/profile/consent", response_model=ProfileResponse)
async def patch_consent(
    payload: ConsentUpdateRequest,
    current_user: CurrentUserDep,
) -> ProfileResponse:
    db = mongodb_manager.get_database()
    return await update_user_consent(db, current_user, payload)


@router.patch("/profile/language", response_model=ProfileResponse)
async def patch_language(
    payload: LanguageUpdateRequest,
    current_user: CurrentUserDep,
) -> ProfileResponse:
    db = mongodb_manager.get_database()
    return await update_user_language(db, current_user, payload.preferred_language)


@router.get("/users/me/export", response_model=UserExportResponse)
async def export_my_data(current_user: CurrentUserDep) -> UserExportResponse:
    db = mongodb_manager.get_database()
    return await export_user_data(db, current_user)


@router.delete("/users/me", response_model=MessageResponse)
async def delete_my_account(
    payload: AccountDeleteRequest,
    response: Response,
    current_user: CurrentUserDep,
    settings: SettingsDep,
) -> MessageResponse:
    db = mongodb_manager.get_database()
    await delete_user_account(db, current_user, payload.password)
    clear_auth_cookies(response, settings)
    return MessageResponse(message="Account and personal profile data deleted permanently.")
