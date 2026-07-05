"""Tests for JWT authentication flow."""

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from trading_platform.core.config import get_settings
from trading_platform.core.container import Container
from trading_platform.infrastructure.events import InMemoryEventBus
from trading_platform.infrastructure.repositories.audit_log_repository_sql import SqlAuditLogRepository
from trading_platform.infrastructure.repositories.platform_settings_repository_sql import SqlPlatformSettingsRepository
from trading_platform.infrastructure.repositories.user_repository_sql import SqlUserRepository
from trading_platform.models.base import Base
from trading_platform.presentation.api import create_app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.asyncio
async def test_login_returns_jwt_for_known_credentials() -> None:
    """A valid demo login should return a signed JWT token."""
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
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "demo@trading.local", "password": "demo1234"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)
    assert data["access_token"].startswith("eyJ")


@pytest.mark.asyncio
async def test_startup_initializes_required_database_tables() -> None:
    """Application startup should create the core database tables automatically."""
    DATABASE_URL = "sqlite+aiosqlite:///:memory:"
    engine = create_async_engine(DATABASE_URL, echo=False, future=True)

    SessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    app = create_app()
    test_container = Container()
    test_container.register("settings", get_settings())
    test_container.register("engine", engine)
    test_container.register("sessionmaker", SessionLocal)
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("platform_settings_repository", lambda session: SqlPlatformSettingsRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with app.router.lifespan_context(app):
        async with AsyncSession(engine) as session:
            result = await session.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='users'"))
            assert result.scalar() == "users"


@pytest.mark.asyncio
async def test_repeated_demo_login_is_idempotent() -> None:
    """Repeated demo logins should reuse the same account instead of crashing."""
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
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("platform_settings_repository", lambda session: SqlPlatformSettingsRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        first_response = await client.post(
            "/api/v1/auth/login",
            json={"email": "demo@trading.local", "password": "demo1234"},
        )
        second_response = await client.post(
            "/api/v1/auth/login",
            json={"email": "demo@trading.local", "password": "demo1234"},
        )

    assert first_response.status_code == 200
    assert second_response.status_code == 200


@pytest.mark.asyncio
async def test_demo_login_does_not_grant_admin_access() -> None:
    """The demo account should remain a general user and not receive admin access."""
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
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("platform_settings_repository", lambda session: SqlPlatformSettingsRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        login_response = await client.post(
            "/api/v1/auth/login",
            json={"email": "demo@trading.local", "password": "demo1234"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        admin_response = await client.get(
            "/api/v1/admin/me",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert admin_response.status_code == 200
    assert admin_response.json()["is_admin"] is False
    assert admin_response.json()["groups"] == []


@pytest.mark.asyncio
async def test_admin_login_grants_admin_access() -> None:
    """The admin account should be persisted and granted admin access."""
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
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("platform_settings_repository", lambda session: SqlPlatformSettingsRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        login_response = await client.post(
            "/api/v1/auth/login",
            json={"email": "admin@trading.local", "password": "admin1234"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        admin_response = await client.get(
            "/api/v1/admin/me",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert admin_response.status_code == 200
    assert admin_response.json()["is_admin"] is True


@pytest.mark.asyncio
async def test_admin_site_settings_can_be_updated_and_retrieved() -> None:
    """An admin user can update and retrieve site settings via the admin endpoint."""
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
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("platform_settings_repository", lambda session: SqlPlatformSettingsRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        login_response = await client.post(
            "/api/v1/auth/login",
            json={"email": "admin@trading.local", "password": "admin1234"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        update_response = await client.put(
            "/api/v1/admin/site-settings",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "site_title": "Test Trading Platform",
                "site_logo_url": "https://example.test/logo.png",
                "footer_text": "© 2026 AI Trading Platform",
                "footer_link_url": "https://example.test",
            },
        )
        assert update_response.status_code == 200
        assert update_response.json()["footer_text"] == "© 2026 AI Trading Platform"
        assert update_response.json()["footer_link_url"] == "https://example.test"

        get_response = await client.get(
            "/api/v1/admin/site-settings",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert get_response.status_code == 200
    data = get_response.json()
    assert data["site_title"] == "Test Trading Platform"
    assert data["site_logo_url"] == "https://example.test/logo.png"
    assert data["footer_text"] == "© 2026 AI Trading Platform"
    assert data["footer_link_url"] == "https://example.test"


@pytest.mark.asyncio
async def test_admin_login_panel_settings_can_be_updated_and_retrieved() -> None:
    """An admin user can update and retrieve login panel settings via the admin endpoint."""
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
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("platform_settings_repository", lambda session: SqlPlatformSettingsRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        login_response = await client.post(
            "/api/v1/auth/login",
            json={"email": "admin@trading.local", "password": "admin1234"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        update_response = await client.put(
            "/api/v1/admin/site-settings",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "site_title": "Test Trading Platform",
                "site_logo_url": "https://example.test/logo.png",
                "footer_text": "© 2026 AI Trading Platform",
                "footer_link_url": "https://example.test",
                "login_panel_title": "Welcome back, trader",
                "login_panel_subtitle": "Manage your desk from one secure place.",
                "login_panel_badge": "Live trading",
            },
        )
        assert update_response.status_code == 200
        assert update_response.json()["login_panel_title"] == "Welcome back, trader"

        get_response = await client.get(
            "/api/v1/admin/site-settings",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert get_response.status_code == 200
    data = get_response.json()
    assert data["login_panel_title"] == "Welcome back, trader"
    assert data["login_panel_subtitle"] == "Manage your desk from one secure place."
    assert data["login_panel_badge"] == "Live trading"


@pytest.mark.asyncio
async def test_demo_login_does_not_grant_admin_access() -> None:
    """The demo account should be a general user without admin access."""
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
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        login_response = await client.post(
            "/api/v1/auth/login",
            json={"email": "demo@trading.local", "password": "demo1234"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        admin_response = await client.get(
            "/api/v1/admin/me",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert admin_response.status_code == 200
    assert admin_response.json()["is_admin"] is False


@pytest.mark.asyncio
async def test_login_rejects_invalid_credentials() -> None:
    """Invalid credentials should return a 401 response."""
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
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "bad@example.com", "password": "wrongpass"},
        )

    assert response.status_code == 401

