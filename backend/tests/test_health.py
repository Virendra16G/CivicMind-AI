"""Automated Phase 0 tests for health, MongoDB connectivity, CORS, and error handling."""

from httpx import ASGITransport, AsyncClient
import pytest

from app.core.config import get_settings
from app.database.mongodb import mongodb_manager
from app.main import app


@pytest.fixture
async def client():
    """Provide an async HTTP client with MongoDB lifecycle initialized."""
    settings = get_settings()
    await mongodb_manager.connect(settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
    await mongodb_manager.disconnect()


async def test_health_endpoint_returns_ok(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["api_version"] == "v1"
    assert data["service"] == "CivicMind AI API"
    assert data["status"] == "ok"
    assert data["database"]["connected"] is True
    assert "X-Request-ID" in response.headers


async def test_database_connectivity_endpoint_verifies_read_write(client: AsyncClient):
    response = await client.get("/api/v1/health/db")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["ping_ok"] is True
    assert data["read_write_verified"] is True
    assert data["collection"] == "system_health_checks"
    assert data["last_heartbeat_id"] == "phase0_heartbeat"


async def test_cors_allows_web_and_mobile_origins(client: AsyncClient):
    response = await client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


async def test_unknown_route_uses_centralized_error_envelope(client: AsyncClient):
    response = await client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "HTTP_404"
    assert data["error"]["request_id"]
