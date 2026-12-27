"""Authentication REST API endpoints (/api/v1/auth/*)."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.api.deps import get_current_user
from app.core.config import Settings, get_settings
from app.core.csrf import (
    REFRESH_COOKIE_NAME,
    clear_auth_cookies,
    is_mobile_client,
    set_auth_cookies,
    verify_csrf_for_cookie_auth,
)
from app.core.rate_limit import enforce_auth_rate_limit
from app.database.mongodb import mongodb_manager
from app.schemas.auth import (
    AuthTokenResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    ResetPasswordRequest,
    UserPublic,
    VerifyEmailRequest,
)
from app.services.auth_service import (
    authenticate_user,
    register_citizen,
    request_password_reset,
    resend_verification_email,
    reset_password_with_token,
    revoke_all_user_sessions,
    revoke_refresh_session,
    rotate_refresh_token,
    serialize_user_public,
    verify_email_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
async def register(payload: RegisterRequest, settings: SettingsDep) -> RegisterResponse:
    db = mongodb_manager.get_database()
    return await register_citizen(db, payload, settings)


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> AuthTokenResponse:
    db = mongodb_manager.get_database()
    mobile = is_mobile_client(request)
    client_type = "mobile" if mobile else "web"
    device_info = request.headers.get("User-Agent", client_type)

    token_response, raw_refresh = await authenticate_user(
        db,
        email=payload.email,
        password=payload.password,
        client_type=client_type,
        device_info=device_info,
        settings=settings,
    )
    if not mobile:
        set_auth_cookies(response, raw_refresh, settings)
    return token_response


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
async def refresh_session(
    request: Request,
    response: Response,
    settings: SettingsDep,
    payload: RefreshRequest | None = None,
) -> AuthTokenResponse:
    mobile = is_mobile_client(request)
    if not mobile:
        verify_csrf_for_cookie_auth(request, settings)
        raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    else:
        raw_refresh = payload.refresh_token if payload else None

    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token was not provided.",
        )

    db = mongodb_manager.get_database()
    client_type = "mobile" if mobile else "web"
    device_info = request.headers.get("User-Agent", client_type)

    token_response, new_raw_refresh = await rotate_refresh_token(
        db,
        raw_refresh_token=raw_refresh,
        client_type=client_type,
        device_info=device_info,
        settings=settings,
    )
    if not mobile:
        set_auth_cookies(response, new_raw_refresh, settings)
    return token_response


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    settings: SettingsDep,
    payload: LogoutRequest | None = None,
) -> MessageResponse:
    mobile = is_mobile_client(request)
    if not mobile:
        verify_csrf_for_cookie_auth(request, settings)
        raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
        clear_auth_cookies(response, settings)
    else:
        raw_refresh = payload.refresh_token if payload else None

    db = mongodb_manager.get_database()
    await revoke_refresh_session(db, raw_refresh_token=raw_refresh)
    return MessageResponse(message="Logged out successfully.")


@router.post("/logout-all", response_model=MessageResponse)
async def logout_all_sessions(
    request: Request,
    response: Response,
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
    settings: SettingsDep,
) -> MessageResponse:
    """Revoke all active refresh token families across all devices for the current user."""
    if not is_mobile_client(request):
        verify_csrf_for_cookie_auth(request, settings)
        clear_auth_cookies(response, settings)

    db = mongodb_manager.get_database()
    revoked = await revoke_all_user_sessions(db, user_id=current_user["_id"])
    return MessageResponse(message=f"Logged out from all active sessions ({revoked} revoked).")


@router.get("/me", response_model=UserPublic)
async def get_me(
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> UserPublic:
    return serialize_user_public(current_user)


@router.post(
    "/verify-email",
    response_model=MessageResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
async def verify_email(payload: VerifyEmailRequest) -> MessageResponse:
    db = mongodb_manager.get_database()
    await verify_email_token(db, raw_token=payload.token)
    return MessageResponse(message="Email address verified successfully.")


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
async def resend_verification(
    payload: ForgotPasswordRequest,
    settings: SettingsDep,
) -> MessageResponse:
    db = mongodb_manager.get_database()
    dev_token = await resend_verification_email(db, email=payload.email, settings=settings)
    return MessageResponse(
        message="If an unverified account exists for that email, a new verification link was sent.",
        dev_token=dev_token,
    )


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    settings: SettingsDep,
) -> MessageResponse:
    db = mongodb_manager.get_database()
    dev_token = await request_password_reset(db, email=payload.email, settings=settings)
    return MessageResponse(
        message="If an account exists for that email, a password reset link has been sent.",
        dev_token=dev_token,
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
async def reset_password(payload: ResetPasswordRequest) -> MessageResponse:
    db = mongodb_manager.get_database()
    await reset_password_with_token(
        db,
        raw_token=payload.token,
        new_password=payload.new_password,
    )
    return MessageResponse(
        message="Password reset successfully. Please log in with your new password."
    )
