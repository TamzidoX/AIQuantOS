"""Tests for AI insights and monitoring endpoints."""

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from trading_platform.core.config import get_settings
from trading_platform.core.container import Container
from trading_platform.infrastructure.repositories.audit_log_repository_sql import SqlAuditLogRepository
from trading_platform.models.base import Base
from trading_platform.presentation.api import create_app


async def _create_test_app() -> FastAPI:
    app = create_app()
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False, future=True)
    async def init_db() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    await init_db()

    SessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    test_container = app.state.container
    test_container.register("settings", get_settings())
    test_container.register("engine", engine)
    test_container.register("sessionmaker", SessionLocal)
    test_container.register(
        "audit_log_repo_factory",
        lambda session: SqlAuditLogRepository(session),
    )
    return app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.asyncio
async def test_ai_insights_endpoint_returns_guidance() -> None:
    """The AI insights endpoint should return safe, non-executing guidance."""
    app = await _create_test_app()
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/ai/insights")

    assert response.status_code == 200
    data = response.json()
    assert "summary" in data
    assert "risk_note" in data


@pytest.mark.asyncio
async def test_monitoring_health_endpoint_reports_system_status() -> None:
    """The monitoring route should report system health and service status."""
    app = await _create_test_app()
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/monitoring/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["services"]["api"] == "online"


@pytest.mark.asyncio
async def test_monitoring_metrics_and_audit_endpoints_return_data() -> None:
    """The monitoring metrics and audit endpoints should expose observable data."""
    app = await _create_test_app()
    async with AsyncClient(app=app, base_url="http://test") as client:
        metrics_response = await client.get("/api/v1/monitoring/metrics")
        assert metrics_response.status_code == 200
        metrics_data = metrics_response.json()
        assert metrics_data["status"] == "healthy"
        assert isinstance(metrics_data["metrics"], dict)

        audit_response = await client.get("/api/v1/monitoring/audit")
        assert audit_response.status_code == 200
        audit_data = audit_response.json()
        assert audit_data["status"] == "healthy"
        assert isinstance(audit_data["audit_log"], list)

