"""Tests for browser-managed runtime settings persistence."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from trading_platform.core.config import get_settings
from trading_platform.core.container import Container
from trading_platform.infrastructure.repositories.platform_settings_repository_sql import (
    SqlPlatformSettingsRepository,
)
from trading_platform.models.base import Base
from trading_platform.presentation.api import create_app


@pytest.mark.asyncio
async def test_runtime_settings_endpoint_persists_updates() -> None:
    """Runtime settings updates should be stored and returned by the API."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    app = create_app()
    test_container = Container()
    test_container.register("settings", get_settings())
    test_container.register("engine", engine)
    test_container.register("sessionmaker", session_factory)

    def repository_factory(session: AsyncSession) -> SqlPlatformSettingsRepository:
        return SqlPlatformSettingsRepository(session)

    test_container.register("platform_settings_repository", repository_factory)
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        put_response = await client.put(
            "/api/v1/trading/settings",
            json={
                "trading_mode": "live",
                "live_trading_enabled": True,
                "risk_limit": 2500.0,
                "max_concurrent_trades": 4,
                "max_symbol_exposure": 0.35,
            },
        )
        get_response = await client.get("/api/v1/trading/settings")

    assert put_response.status_code == 200
    data = get_response.json()
    assert data["trading_mode"] == "live"
    assert data["live_trading_enabled"] is True
    assert data["risk_limit"] == 2500.0
    assert data["max_concurrent_trades"] == 4
    assert data["max_symbol_exposure"] == 0.35

