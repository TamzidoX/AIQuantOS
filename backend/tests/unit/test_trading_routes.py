"""Tests for trading strategy and risk routes."""

import pytest
from httpx import AsyncClient

from trading_platform.main import app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.asyncio
async def test_trading_strategy_routes_return_catalog() -> None:
    """Strategy routes should return the configured strategy catalog."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/trading/strategies")

    assert response.status_code == 200
    data = response.json()
    assert len(data["strategies"]) >= 2


@pytest.mark.asyncio
async def test_risk_check_endpoint_reports_approval() -> None:
    """Risk checks should validate hypothetical orders."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/trading/risk/check",
            json={"quantity": 1, "notional": 1000},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["approved"] is True


@pytest.mark.asyncio
async def test_trading_overview_endpoint_returns_dashboard_snapshot() -> None:
    """The overview route should return a portfolio snapshot for the shell UI."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/trading/overview")

    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "paper"
    assert data["account"]["equity"] >= 0
    assert len(data["positions"]) >= 0
    assert len(data["watchlist"]) >= 1


@pytest.mark.asyncio
async def test_trading_performance_endpoint_returns_metrics() -> None:
    """The analytics endpoint should return strategy performance metrics."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/trading/analytics/performance")

    assert response.status_code == 200
    data = response.json()
    assert data["win_rate"] >= 0
    assert data["profit_factor"] >= 0
    assert len(data["strategy_comparison"]) >= 1


@pytest.mark.asyncio
async def test_trading_journal_endpoint_returns_entries() -> None:
    """The journal endpoint should return structured notes for review."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/trading/journal", params={"q": "EMA"})

    assert response.status_code == 200
    data = response.json()
    assert len(data["entries"]) >= 1
    assert data["entries"][0]["strategy"] == "EMA"

