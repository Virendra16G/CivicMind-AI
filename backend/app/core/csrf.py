"""Cookie and CSRF protection helpers for Web clients vs cookie-less Mobile clients."""

import secrets

from fastapi import HTTPException, Request, Response, status

from app.core.config import Settings

REFRESH_COOKIE_NAME = "refresh_token"
CSRF_COOKIE_NAME = "csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"
CLIENT_TYPE_HEADER = "X-Client-Type"


def is_mobile_client(request: Request) -> bool:
    """Return True when the caller explicitly identifies as a cookie-less mobile client."""
    return request.headers.get(CLIENT_TYPE_HEADER, "").strip().lower() == "mobile"


def set_auth_cookies(response: Response, refresh_token: str, settings: Settings) -> str:
    """Attach HttpOnly refresh_token cookie and readable csrf_token cookie for Web clients."""
    max_age = settings.refresh_token_expire_days * 24 * 60 * 60
    csrf_token = secrets.token_urlsafe(24)

    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=max_age,
        path=f"{settings.api_v1_prefix}/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=max_age,
        path="/",
    )
    return csrf_token


def clear_auth_cookies(response: Response, settings: Settings) -> None:
    """Clear auth cookies on logout or account deletion."""
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=f"{settings.api_v1_prefix}/auth",
    )
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/")


def verify_csrf_for_cookie_auth(request: Request, settings: Settings) -> None:
    """Enforce Double-Submit Cookie + Origin check on Web cookie-based auth endpoints."""
    if is_mobile_client(request):
        return

    origin = request.headers.get("Origin")
    if origin and origin not in settings.cors_origin_list:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origin not allowed for cookie-based authentication.",
        )

    cookie_csrf = request.cookies.get(CSRF_COOKIE_NAME)
    header_csrf = request.headers.get(CSRF_HEADER_NAME)
    if not cookie_csrf or not header_csrf or not secrets.compare_digest(cookie_csrf, header_csrf):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed. Missing or mismatched X-CSRF-Token.",
        )
