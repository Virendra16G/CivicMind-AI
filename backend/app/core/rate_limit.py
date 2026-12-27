"""Lightweight sliding-window IP rate limiter for authentication endpoints."""

import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings


class SlidingWindowRateLimiter:
    """In-memory per-key sliding-window rate limiter (Redis-swappable in production)."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        bucket = self._hits[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication requests. Please wait and try again.",
            )
        bucket.append(now)

    def reset(self) -> None:
        """Clear all recorded hits (useful in automated tests)."""
        self._hits.clear()


auth_rate_limiter = SlidingWindowRateLimiter()


def enforce_auth_rate_limit(
    request: Request,
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> None:
    """FastAPI dependency enforcing per-IP rate limiting on sensitive auth routes."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"{request.url.path}:{client_ip}"
    auth_rate_limiter.check(
        key=key,
        max_requests=settings.auth_rate_limit_max_requests,
        window_seconds=settings.auth_rate_limit_window_seconds,
    )
