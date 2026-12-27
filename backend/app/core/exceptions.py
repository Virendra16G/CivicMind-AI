"""Centralized HTTP and application exception handlers."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("civicmind.exceptions")


def _get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def _error_payload(code: str, message: str, request_id: str) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "request_id": request_id,
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Register uniform JSON error responses across all endpoints."""

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        code = f"HTTP_{exc.status_code}"
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(code=code, message=message, request_id=request_id),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        logger.warning("Validation error [request_id=%s]: %s", request_id, exc.errors())
        return JSONResponse(
            status_code=422,
            content=_error_payload(
                code="VALIDATION_ERROR",
                message="One or more request fields are invalid.",
                request_id=request_id,
            ),
        )

    @app.exception_handler(PyMongoError)
    async def pymongo_exception_handler(request: Request, exc: PyMongoError) -> JSONResponse:
        request_id = _get_request_id(request)
        logger.error("Database error [request_id=%s]: %s", request_id, str(exc))
        return JSONResponse(
            status_code=503,
            content=_error_payload(
                code="DATABASE_UNAVAILABLE",
                message=(
                    "Database service is currently unavailable. "
                    "Please verify MongoDB connectivity."
                ),
                request_id=request_id,
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        request_id = _get_request_id(request)
        logger.exception("Unhandled error [request_id=%s]: %s", request_id, str(exc))
        return JSONResponse(
            status_code=500,
            content=_error_payload(
                code="INTERNAL_SERVER_ERROR",
                message="An unexpected error occurred.",
                request_id=request_id,
            ),
        )
