"""Tests for profile editing and social authentication flows."""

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
async def test_social_login_creates_account_and_returns_token() -> None:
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
        response = await client.post(
            "/api/v1/auth/social",
            json={
                "provider": "google",
                "email": "social@example.com",
                "display_name": "Social User",
                "profile_picture_url": "https://example.com/avatar.png",
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["access_token"].startswith("eyJ")
    assert data["provider"] == "google"


@pytest.mark.asyncio
async def test_profile_update_supports_phone_and_password_change() -> None:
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
            json={"email": "profile@example.com", "password": "securepass123", "display_name": "Profile User"},
        )
        token = register_response.json()["access_token"]

        update_response = await client.put(
            "/api/v1/accounts/me",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "display_name": "Updated Profile",
                "phone_number": "+8801711223344",
                "profile_picture_url": "https://example.com/new.png",
                "password": "newpass1234",
            },
        )

        assert update_response.status_code == 200
        body = update_response.json()
        assert body["display_name"] == "Updated Profile"
        assert body["phone_number"] == "+8801711223344"
        assert body["profile_picture_url"] == "https://example.com/new.png"
