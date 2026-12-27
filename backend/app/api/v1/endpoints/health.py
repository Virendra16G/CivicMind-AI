"""Health and database connectivity endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.config import Settings, get_settings
from app.database.mongodb import mongodb_manager
from app.schemas.health import DatabaseCheckResponse, HealthResponse
from app.services.health_service import get_health_status, verify_database_connectivity

router = APIRouter(tags=["Health & Diagnostics"])
SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="API health check",
    description="Returns API readiness and MongoDB ping status.",
)
async def health_check(settings: SettingsDep) -> HealthResponse:
    return await get_health_status(settings=settings, db_manager=mongodb_manager)


@router.get(
    "/health/db",
    response_model=DatabaseCheckResponse,
    summary="Database connectivity verification",
    description=(
        "Development endpoint that verifies MongoDB ping and read/write "
        "against a lightweight test collection."
    ),
)
async def database_health_check(
    response: Response,
    settings: SettingsDep,
) -> DatabaseCheckResponse:
    result = await verify_database_connectivity(settings=settings, db_manager=mongodb_manager)
    if result.status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
