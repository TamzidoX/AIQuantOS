"""Health check endpoints."""

from typing import Any

from fastapi import APIRouter, Depends

from trading_platform.application.handlers import HealthQueryHandler
from trading_platform.application.queries import GetHealthQuery
from trading_platform.core.container import Container, get_container_dependency

router = APIRouter()


def get_health_handler(
    container: Container = Depends(get_container_dependency),
) -> HealthQueryHandler:
    """Dependency injection for health query handler."""
    return HealthQueryHandler(container)


@router.get("/health")
async def health_check(
    handler: HealthQueryHandler = Depends(get_health_handler),
) -> dict[str, Any]:
    """Return platform health status."""
    return await handler.handle(GetHealthQuery())


@router.get("/health/live")
async def liveness() -> dict[str, str]:
    """Kubernetes liveness probe."""
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness(
    handler: HealthQueryHandler = Depends(get_health_handler),
) -> dict[str, Any]:
    """Kubernetes readiness probe."""
    result = await handler.handle(GetHealthQuery(include_dependencies=True))
    return {"status": result["status"], "ready": result["status"] == "healthy"}
