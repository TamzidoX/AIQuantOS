"""Tests for AI settings persistence through the admin settings endpoint."""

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
async def test_ai_settings_are_persisted_and_returned() -> None:
    """AI provider settings should be stored and returned by the settings API."""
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
                "trading_mode": "paper",
                "live_trading_enabled": False,
                "risk_limit": 1000.0,
                "max_concurrent_trades": 3,
                "max_symbol_exposure": 0.2,
                "ai_provider": "custom",
                "ai_api_key": "secret-key",
                "ai_base_url": "https://example.test/v1",
                "ai_model": "gpt-4o-mini",
                "ai_enabled": True,
            },
        )
        get_response = await client.get("/api/v1/trading/settings")

    assert put_response.status_code == 200
    data = get_response.json()
    assert data["ai_provider"] == "custom"
    assert data["ai_api_key"] == "secret-key"
    assert data["ai_base_url"] == "https://example.test/v1"
    assert data["ai_model"] == "gpt-4o-mini"
    assert data["ai_enabled"] is True
