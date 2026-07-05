"""Integration tests for Phase 4 strategy and backtest endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from trading_platform.core.config import get_settings
from trading_platform.core.container import Container
from trading_platform.infrastructure.events import InMemoryEventBus
from trading_platform.infrastructure.repositories.account_repository_sql import SqlAccountRepository
from trading_platform.infrastructure.repositories.order_repository_sql import SqlOrderRepository
from trading_platform.infrastructure.repositories.user_repository_sql import SqlUserRepository
from trading_platform.models.base import Base
from trading_platform.presentation.api import create_app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.asyncio
async def test_phase4_strategy_creation_backtest_and_ai_analysis() -> None:
    DATABASE_URL = "sqlite+aiosqlite:///:memory:"
    engine = create_async_engine(DATABASE_URL, echo=False, future=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    SessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    app = create_app()
    container = app.state.container
    container.register("engine", engine)
    container.register("sessionmaker", SessionLocal)

    def user_repo_factory(session: AsyncSession) -> SqlUserRepository:
        return SqlUserRepository(session)

    def account_repo_factory(session: AsyncSession) -> SqlAccountRepository:
        return SqlAccountRepository(session)

    def order_repo_factory(session: AsyncSession) -> SqlOrderRepository:
        return SqlOrderRepository(session)

    container.register("user_repo_factory", user_repo_factory)
    container.register("account_repo_factory", account_repo_factory)
    container.register("order_repo_factory", order_repo_factory)
    container.register("event_bus", InMemoryEventBus())

    async with AsyncClient(app=app, base_url="http://test") as client:
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "phase4@example.com",
                "password": "strongpassword",
                "display_name": "Phase 4 User",
            },
        )
        assert register_response.status_code == 201
        token = register_response.json()["access_token"]

        strategy_response = await client.post(
            "/api/v1/strategies",
            json={"name": "Mean Reversion", "description": "Test strategy"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert strategy_response.status_code == 201
        strategy_data = strategy_response.json()
        assert strategy_data["name"] == "Mean Reversion"

        backtest_response = await client.post(
            f"/api/v1/strategies/{strategy_data['id']}/backtest",
            json={"strategy_version_id": strategy_data["version_id"], "params": {"lookback": 14}},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert backtest_response.status_code == 202
        backtest_data = backtest_response.json()
        assert backtest_data["status"] == "completed"

        ai_response = await client.post(
            "/api/v1/strategies/analyze",
            json={"symbol": "EURUSD", "context": "Bullish momentum"},
        )
        assert ai_response.status_code == 200
        ai_data = ai_response.json()
        assert "analysis" in ai_data

