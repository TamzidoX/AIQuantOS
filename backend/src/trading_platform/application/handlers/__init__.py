"""Command and query handlers."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from trading_platform.application.queries import GetHealthQuery
from trading_platform.core.config import Settings
from trading_platform.core.container import Container


class HealthQueryHandler:
    """Handle health status queries."""

    def __init__(self, container: Container) -> None:
        self._container = container

    async def _check_database(self) -> str:
        if not self._container.has("sessionmaker"):
            return "missing"

        session_factory = self._container.resolve("sessionmaker")
        try:
            async with session_factory() as session:  # type: AsyncSession
                await session.execute(select(1))
            return "ok"
        except Exception:
            return "fail"

    async def _check_redis(self) -> str:
        if not self._container.has("redis_client"):
            return "missing"

        redis_client = self._container.resolve("redis_client")
        try:
            if hasattr(redis_client, "ping"):
                result = await redis_client.ping()
                return "ok" if result else "fail"
            return "fail"
        except Exception:
            return "fail"

    async def handle(self, query: GetHealthQuery) -> dict[str, Any]:
        """Return platform health payload."""
        settings: Settings = self._container.settings
        payload: dict[str, Any] = {
            "status": "healthy",
            "app_name": settings.app_name,
            "environment": settings.app_env,
            "trading_mode": settings.effective_trading_mode.value,
            "live_trading_enabled": settings.live_trading_enabled,
        }
        if query.include_dependencies:
            database_status = await self._check_database()
            redis_status = await self._check_redis()
            payload["dependencies"] = {
                "database": database_status,
                "redis": redis_status,
            }
            if database_status != "ok" or redis_status != "ok":
                payload["status"] = "degraded"
        return payload
