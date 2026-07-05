"""Integration tests for Phase 3 broker and market data endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from uuid import uuid4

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
async def test_phase3_broker_connect_and_market_data_endpoints() -> None:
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

    async with AsyncClient(app=app, base_url="http://test") as client:
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "phase3@example.com",
                "password": "strongpassword",
                "display_name": "Phase 3 User",
            },
        )
        assert register_response.status_code == 201
        token = register_response.json()["access_token"]

        connect_payload = {
            "broker": "MT5",
            "server": "demo.mt5.local",
            "login": "demo_user",
            "password": "secretpass",
            "account_id": "MT5-ACC-100",
            "currency": "USD",
            "mode": "paper",
            "live_enabled": False,
            "account_metadata": {"region": "EU"},
        }

        connect_response = await client.post(
            "/api/v1/brokers/connect",
            json=connect_payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert connect_response.status_code == 201
        broker_data = connect_response.json()
        assert broker_data["broker"] == "MT5"
        assert broker_data["account_id"] == "MT5-ACC-100"
        assert broker_data["connected"] is False

        sync_response = await client.get(
            f"/api/v1/brokers/{broker_data['id']}/sync",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert sync_response.status_code == 200
        sync_data = sync_response.json()
        assert sync_data["status"] == "synced"
        assert sync_data["tick"]["symbol"] == "EURUSD"

        symbols_response = await client.get(
            f"/api/v1/brokers/{broker_data['id']}/symbols",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert symbols_response.status_code == 200
        assert len(symbols_response.json()["symbols"]) >= 3

        search_response = await client.get("/api/v1/symbols?q=EUR", headers={"Authorization": f"Bearer {token}"})
        assert search_response.status_code == 200
        symbols = search_response.json()["symbols"]
        assert any(symbol["symbol"] == "EURUSD" for symbol in symbols)

        bars_response = await client.get(
            "/api/v1/symbols/EURUSD/bars?tf=1m&limit=5",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert bars_response.status_code == 200
        bars_payload = bars_response.json()
        assert bars_payload["symbol"] == "EURUSD"
        assert len(bars_payload["bars"]) == 5

        watchlist_response = await client.get(
            "/api/v1/watchlists",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert watchlist_response.status_code == 200
        watchlists = watchlist_response.json()["watchlists"]
        assert len(watchlists) == 1
        assert "EURUSD" in watchlists[0]["symbols"]

