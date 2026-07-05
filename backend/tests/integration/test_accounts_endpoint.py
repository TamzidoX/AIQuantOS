"""Integration tests for account and authentication endpoints."""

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
async def test_register_login_and_account_lifecycle() -> None:
    """Users can register, authenticate, and manage trading accounts."""
    DATABASE_URL = "sqlite+aiosqlite:///:memory:"
    engine = create_async_engine(DATABASE_URL, echo=False, future=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    SessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    app = create_app()
    test_container = Container()
    test_container.register("settings", get_settings())
    test_container.register("engine", engine)
    test_container.register("sessionmaker", SessionLocal)

    def user_repo_factory(session: AsyncSession) -> SqlUserRepository:
        return SqlUserRepository(session)

    def account_repo_factory(session: AsyncSession) -> SqlAccountRepository:
        return SqlAccountRepository(session)

    def order_repo_factory(session: AsyncSession) -> SqlOrderRepository:
        return SqlOrderRepository(session)

    test_container.register("user_repo_factory", user_repo_factory)
    test_container.register("account_repo_factory", account_repo_factory)
    test_container.register("order_repo_factory", order_repo_factory)
    test_container.register("event_bus", InMemoryEventBus())
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "password": "strongpassword",
                "display_name": "Quant User",
            },
        )
        assert register_response.status_code == 201
        token = register_response.json()["access_token"]

        account_payload = {
            "broker": "MockBroker",
            "account_id": "ACC-12345",
            "currency": "USD",
            "mode": "paper",
            "live_enabled": False,
            "account_metadata": {"region": "EU"},
        }
        create_response = await client.post(
            "/api/v1/accounts",
            json=account_payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert create_response.status_code == 201
        account_data = create_response.json()
        assert account_data["broker"] == "MockBroker"
        assert account_data["account_id"] == "ACC-12345"

        list_response = await client.get(
            "/api/v1/accounts",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert list_response.status_code == 200
        accounts = list_response.json()
        assert len(accounts) == 1
        assert accounts[0]["broker"] == "MockBroker"

        order_payload = {
            "account_id": account_data["id"],
            "instrument_id": str(uuid4()),
            "side": "buy",
            "type": "market",
            "price": 1.2345,
            "volume": 10.0,
        }

        order_response = await client.post(
            "/api/v1/trading/orders",
            json=order_payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert order_response.status_code == 201
        order_id = order_response.json()["order_id"]

        order_fetch = await client.get(
            f"/api/v1/trading/orders/{order_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert order_fetch.status_code == 200
        fetched_order = order_fetch.json()
        assert fetched_order["id"] == order_id
        assert fetched_order["account_id"] == account_data["id"]

        account_fetch = await client.get(
            f"/api/v1/accounts/{account_data['id']}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert account_fetch.status_code == 200
        fetched_account = account_fetch.json()
        assert fetched_account["broker"] == "MockBroker"
        assert fetched_account["account_id"] == "ACC-12345"

