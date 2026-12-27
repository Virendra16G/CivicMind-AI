"""Health and database connectivity response schemas."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class DatabaseStatusSummary(BaseModel):
    connected: bool
    database_name: str
    latency_ms: Optional[float] = None
    error: Optional[str] = None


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
    latency_ms: Optional[float] = None
    last_heartbeat_id: Optional[str] = None
    checked_at: datetime
    error: Optional[str] = None
