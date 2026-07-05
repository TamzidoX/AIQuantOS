"""Tests for admin group management flows."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from trading_platform.core.config import get_settings
from trading_platform.core.container import Container
from trading_platform.infrastructure.events import InMemoryEventBus
from trading_platform.infrastructure.repositories.audit_log_repository_sql import SqlAuditLogRepository
from trading_platform.infrastructure.repositories.user_repository_sql import SqlUserRepository
from trading_platform.models.base import Base
from trading_platform.presentation.api import create_app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.asyncio
async def test_admin_can_create_and_assign_user_groups() -> None:
    """Admin users should be able to create groups and assign members to them."""
    database_url = "sqlite+aiosqlite:///:memory:"
    engine = create_async_engine(database_url, echo=False, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    app = create_app()
    test_container = Container()
    test_container.register("settings", get_settings())
    test_container.register("engine", engine)
    test_container.register("sessionmaker", session_factory)
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        register_response = await client.post(
            "/api/v1/auth/register",
            json={"email": "analyst@example.com", "password": "securepass123"},
        )
        assert register_response.status_code == 201

        login_response = await client.post(
            "/api/v1/auth/login",
            json={"email": "admin@trading.local", "password": "admin1234"},
        )
        assert login_response.status_code == 200
        admin_token = login_response.json()["access_token"]

        create_group_response = await client.post(
            "/api/v1/admin/groups",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"name": "research", "description": "The research team", "permissions": ["trading:read"], "is_admin": False},
        )
        assert create_group_response.status_code == 201
        created_group = create_group_response.json()
        assert created_group["name"] == "research"

        assign_response = await client.post(
            f"/api/v1/admin/groups/{created_group['id']}/users",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"email": "analyst@example.com"},
        )
        assert assign_response.status_code == 200

        groups_response = await client.get(
            "/api/v1/admin/groups",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert groups_response.status_code == 200
        groups = groups_response.json()["groups"]
        assert any(group["name"] == "research" for group in groups)
