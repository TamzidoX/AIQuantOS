"""FastAPI application factory."""

import inspect
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from trading_platform.application.handlers.trading import register_execution_event_handlers
from trading_platform.core.config import get_settings
from trading_platform.core.container import Container
from trading_platform.core.logging import configure_logging, get_logger
from trading_platform.execution import ExecutionEngine
from trading_platform.infrastructure.content import InMemoryDeveloperProfileRepository
from trading_platform.infrastructure.di.container import create_container as create_infra_container
from trading_platform.infrastructure.events import InMemoryEventBus
from trading_platform.infrastructure.gemini import create_gemini_client
from trading_platform.infrastructure.mt5 import create_mt5_adapter, create_mt5_manager
from trading_platform.infrastructure.redis import create_redis_client
from trading_platform.infrastructure.repositories.audit_log_repository_sql import (
    SqlAuditLogRepository,
)
from trading_platform.infrastructure.repositories.platform_settings_repository_sql import (
    SqlPlatformSettingsRepository,
)
from trading_platform.models.base import Base
from trading_platform.monitoring import MetricsCollector
from trading_platform.presentation.api.routes import (
    admin,
    ai,
    accounts,
    mt5_gateway,
    auth,
    brokers,
    health,
    market_data,
    monitoring,
    platform,
    strategies,
    system,
    trading,
)
from trading_platform.presentation.api.websockets import market
from trading_platform.risk import RiskManager

logger = get_logger("api")


def _ensure_service(container, name, factory):
    if not container.has(name):
        parameters = inspect.signature(factory).parameters
        if len(parameters) == 0:
            container.register(name, factory())
        else:
            container.register(name, factory)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application startup and shutdown lifecycle."""
    container = app.state.container
    settings = container.settings
    configure_logging(level="DEBUG" if settings.app_debug else "INFO")
    _ensure_service(container, "event_bus", lambda: InMemoryEventBus())
    _ensure_service(container, "mt5", lambda: create_mt5_adapter(settings))
    _ensure_service(container, "mt5_manager", lambda: create_mt5_manager(settings))
    _ensure_service(container, "gemini", lambda: create_gemini_client(settings))
    if not container.has("redis_client"):
        container.register("redis_client", create_redis_client(settings))
    _ensure_service(
        container,
        "developer_profile_repository",
        lambda: InMemoryDeveloperProfileRepository(),
    )
    _ensure_service(container, "metrics_collector", lambda: MetricsCollector())
    _ensure_service(
        container,
        "audit_log_repo_factory",
        lambda session: SqlAuditLogRepository(session),
    )
    # infrastructure wiring (engine, sessionmaker, repo factories)
    infra = create_infra_container()
    _ensure_service(
        container,
        "platform_settings_repository",
        lambda session: SqlPlatformSettingsRepository(session),
    )
    _ensure_service(container, "engine", lambda: infra.get("engine"))
    _ensure_service(container, "sessionmaker", lambda: infra.get("sessionmaker"))
    _ensure_service(container, "order_repo_factory", lambda: infra.get("order_repo_factory"))
    _ensure_service(
        container,
        "execution_engine",
        lambda: ExecutionEngine(settings, RiskManager(settings)),
    )
    register_execution_event_handlers(container)
    engine = container.resolve("engine")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    logger.info(
        "Starting %s in %s mode (live=%s)",
        settings.app_name,
        settings.effective_trading_mode.value,
        settings.is_live_trading,
    )
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Ultimate Enterprise AI Trading Platform API",
        lifespan=lifespan,
    )
    app.state.container = Container()
    app.state.container.register(
        "developer_profile_repository",
        InMemoryDeveloperProfileRepository(),
    )
    app.state.container.register("settings", settings)
    app.state.container.register(
        "execution_engine",
        ExecutionEngine(settings, RiskManager(settings)),
    )
    app.state.container.register(
        "platform_settings_repository",
        lambda session: SqlPlatformSettingsRepository(session),
    )
    app.state.container.register("event_bus", InMemoryEventBus())
    app.state.container.register("mt5", create_mt5_adapter(settings))
    app.state.container.register("mt5_manager", create_mt5_manager(settings))
    app.state.container.register("gemini", create_gemini_client(settings))
    app.state.container.register("metrics_collector", MetricsCollector())
    app.state.container.register("redis_client", create_redis_client(settings))
    app.state.container.register(
        "audit_log_repo_factory",
        lambda session: SqlAuditLogRepository(session),
    )
    # register infra components eagerly for request-time resolution
    infra = create_infra_container()
    app.state.container.register("engine", infra.get("engine"))
    app.state.container.register("sessionmaker", infra.get("sessionmaker"))
    app.state.container.register("order_repo_factory", infra.get("order_repo_factory"))
    app.state.container.register("user_repo_factory", infra.get("user_repo_factory"))
    app.state.container.register("account_repo_factory", infra.get("account_repo_factory"))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router, prefix="/api/v1", tags=["health"])
    app.include_router(auth.router, prefix="/api/v1", tags=["auth"])
    app.include_router(admin.router, prefix="/api/v1", tags=["admin"])
    app.include_router(accounts.router, prefix="/api/v1", tags=["accounts"])
    app.include_router(brokers.router, prefix="/api/v1", tags=["brokers"])
    app.include_router(system.router, prefix="/api/v1", tags=["system"])
    app.include_router(platform.router, prefix="/api/v1", tags=["platform"])
    app.include_router(trading.router, prefix="/api/v1", tags=["trading"])
    app.include_router(mt5_gateway.router, prefix="/api/v1", tags=["mt5"])
    app.include_router(market_data.router, prefix="/api/v1", tags=["market"])
    app.include_router(strategies.router, prefix="/api/v1", tags=["strategies"])
    app.include_router(ai.router, prefix="/api/v1", tags=["ai"])
    app.include_router(monitoring.router, prefix="/api/v1", tags=["monitoring"])
    app.include_router(market.router, prefix="/ws", tags=["websockets"])
    return app
