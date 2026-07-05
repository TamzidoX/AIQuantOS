import pytest
import asyncio

from uuid import uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from trading_platform.models.base import Base
from trading_platform.infrastructure.repositories.audit_log_repository_sql import SqlAuditLogRepository
from trading_platform.infrastructure.repositories.account_repository_sql import SqlAccountRepository
from trading_platform.infrastructure.repositories.order_repository_sql import SqlOrderRepository
from trading_platform.infrastructure.repositories.user_repository_sql import SqlUserRepository
from trading_platform.infrastructure.events import InMemoryEventBus
from trading_platform.core.config import get_settings
from trading_platform.core.container import Container
from trading_platform.presentation.api import create_app


@pytest.mark.asyncio
async def test_place_order_endpoint():
    DATABASE_URL = "sqlite+aiosqlite:///:memory:"
    engine = create_async_engine(DATABASE_URL, echo=False, future=True)

    # create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    SessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # build app and inject test container
    app = create_app()
    test_container = Container()
    test_container.register("settings", get_settings())
    test_container.register("engine", engine)
    test_container.register("sessionmaker", SessionLocal)

    def order_repo_factory(session: AsyncSession):
        return SqlOrderRepository(session)

    def user_repo_factory(session: AsyncSession):
        return SqlUserRepository(session)

    def account_repo_factory(session: AsyncSession):
        return SqlAccountRepository(session)

    def audit_log_repo_factory(session: AsyncSession):
        return SqlAuditLogRepository(session)

    test_container.register("order_repo_factory", order_repo_factory)
    test_container.register("user_repo_factory", user_repo_factory)
    test_container.register("account_repo_factory", account_repo_factory)
    test_container.register("audit_log_repo_factory", audit_log_repo_factory)
    test_container.register("event_bus", InMemoryEventBus())
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "orderuser@example.com",
                "password": "StrongP@ssw0rd",
                "display_name": "Order User",
            },
        )
        assert register_response.status_code == 201
        token = register_response.json()["access_token"]

        account_response = await client.post(
            "/api/v1/accounts",
            json={
                "broker": "MockBroker",
                "account_id": "ORDER-ACC-1",
                "currency": "USD",
                "mode": "paper",
                "live_enabled": False,
                "account_metadata": {"region": "US"},
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert account_response.status_code == 201
        account_id = account_response.json()["id"]

        order_payload = {
            "account_id": account_id,
            "instrument_id": str(uuid4()),
            "side": "buy",
            "type": "market",
            "price": 1.2345,
            "volume": 10.0,
        }
        r = await client.post(
            "/api/v1/trading/orders",
            json=order_payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 201
        data = r.json()
        assert "order_id" in data

