"""Tests for health API endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from trading_platform.main import app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.asyncio
async def test_health_endpoint_returns_healthy() -> None:
    """Health endpoint must return healthy status."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["trading_mode"] == "paper"
    assert data["live_trading_enabled"] is False

