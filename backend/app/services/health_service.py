"""Health and database verification service logic."""

import time
from datetime import datetime, timezone

from pymongo.errors import PyMongoError

from app.core.config import Settings
from app.database.mongodb import MongoDBManager
from app.schemas.health import (
    DatabaseCheckResponse,
    DatabaseStatusSummary,
    HealthResponse,
)

TEST_COLLECTION_NAME = "system_health_checks"


async def get_health_status(
    settings: Settings, db_manager: MongoDBManager
) -> HealthResponse:
    """Build API health response with live MongoDB ping status."""
    connected, latency_ms, error = await db_manager.ping()
    return HealthResponse(
        status="ok" if connected else "degraded",
        service=settings.app_name,
        environment=settings.app_env,
        api_version="v1",
        timestamp=datetime.now(timezone.utc),
        database=DatabaseStatusSummary(
            connected=connected,
            database_name=settings.mongodb_db_name,
            latency_ms=latency_ms,
            error=error,
        ),
    )


async def verify_database_connectivity(
    settings: Settings, db_manager: MongoDBManager
) -> DatabaseCheckResponse:
    """Verify MongoDB ping plus read/write against a lightweight Phase 0 test collection."""
    checked_at = datetime.now(timezone.utc)
    ping_ok, _, ping_error = await db_manager.ping()

    if not ping_ok:
        return DatabaseCheckResponse(
            status="error",
            database_name=settings.mongodb_db_name,
            collection=TEST_COLLECTION_NAME,
            ping_ok=False,
            read_write_verified=False,
            latency_ms=None,
            last_heartbeat_id=None,
            checked_at=checked_at,
            error=ping_error or "Unable to reach MongoDB.",
        )

    start = time.perf_counter()
    try:
        db = db_manager.get_database()
        collection = db[TEST_COLLECTION_NAME]

        # Upsert a single heartbeat document so repeated dev checks do not bloat the DB
        await collection.update_one(
            {"_id": "phase0_heartbeat"},
            {
                "$set": {
                    "service": settings.app_name,
                    "environment": settings.app_env,
                    "last_checked_at": checked_at,
                }
            },
            upsert=True,
        )
        doc = await collection.find_one({"_id": "phase0_heartbeat"})
        latency_ms = round((time.perf_counter() - start) * 1000, 2)

        return DatabaseCheckResponse(
            status="ok" if doc is not None else "error",
            database_name=settings.mongodb_db_name,
            collection=TEST_COLLECTION_NAME,
            ping_ok=True,
            read_write_verified=doc is not None,
            latency_ms=latency_ms,
            last_heartbeat_id=str(doc["_id"]) if doc else None,
            checked_at=checked_at,
            error=None if doc is not None else "Heartbeat write succeeded but read returned None.",
        )
    except PyMongoError as exc:
        return DatabaseCheckResponse(
            status="error",
            database_name=settings.mongodb_db_name,
            collection=TEST_COLLECTION_NAME,
            ping_ok=True,
            read_write_verified=False,
            latency_ms=None,
            last_heartbeat_id=None,
            checked_at=checked_at,
            error=str(exc),
        )
