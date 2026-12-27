"""CivicMind AI FastAPI application entrypoint."""

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.database.indexes import ensure_indexes
from app.database.mongodb import mongodb_manager
from app.database.seed import seed_official_domains, seed_sample_schemes

settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger("civicmind.main")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Manage startup and shutdown resources cleanly."""
    logger.info("Starting %s in '%s' mode...", settings.app_name, settings.app_env)
    connected = await mongodb_manager.connect(settings)
    if connected:
        try:
            db = mongodb_manager.get_database()
            await ensure_indexes(db)
            await seed_official_domains(db)
            if settings.is_dev_or_test:
                await seed_sample_schemes(db)
        except (PyMongoError, OSError, ValueError) as exc:
            logger.warning(
                "MongoDB index/seed initialization encountered an error: %s. "
                "Continuing startup in degraded mode.",
                exc,
            )
    yield
    await mongodb_manager.disconnect()
    logger.info("%s stopped cleanly.", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="CivicMind AI — Citizen Assistance Platform API (Phase 0 Foundation)",
    lifespan=lifespan,
)

# CORS middleware for Web (Vite) and Mobile (Expo) clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    """Attach a unique X-Request-ID header to every request/response."""
    request_id = request.headers.get("X-Request-ID") or f"req_{uuid.uuid4().hex[:12]}"
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


register_exception_handlers(app)
app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    """Minimal root endpoint pointing developers to docs and health."""
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "health": f"{settings.api_v1_prefix}/health",
    }
