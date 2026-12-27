"""Health and database connectivity response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class DatabaseStatusSummary(BaseModel):
    connected: bool
    database_name: str
    latency_ms: float | None = None
    error: str | None = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    environment: str
    api_version: str
    timestamp: datetime
    database: DatabaseStatusSummary


class DatabaseCheckResponse(BaseModel):
    status: Literal["ok", "error"]
    database_name: str
    collection: str
    ping_ok: bool
    read_write_verified: bool
    latency_ms: float | None = None
    last_heartbeat_id: str | None = None
    checked_at: datetime
    error: str | None = None
