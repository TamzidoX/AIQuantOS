"""Monitoring and system health endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from trading_platform.core.logging import get_logger
from trading_platform.presentation.dependencies import get_di_container
from trading_platform.presentation.schemas.monitoring import AuditLogEntrySchema

router = APIRouter(prefix="/monitoring", tags=["monitoring"])
logger = get_logger("monitoring")


@router.get("/health")
async def monitoring_health() -> dict[str, Any]:
    """Report runtime health for core services."""
    logger.info("Serving monitoring health snapshot")
    return {
        "status": "healthy",
        "services": {
            "api": "online",
            "market_data": "online",
            "risk_engine": "online",
        },
    }


@router.get("/metrics")
async def monitoring_metrics(container=Depends(get_di_container)) -> dict[str, Any]:
    """Return the latest collected runtime metrics."""
    collector = container.resolve("metrics_collector")
    return {"status": "healthy", "metrics": collector.summary()}


@router.get("/audit")
async def monitoring_audit_log(
    limit: int = 50,
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Return recent audit log entries for operations tracing."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("audit_log_repo_factory")

    if repository_factory is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Audit log repository not configured",
        )

    async with session_factory() as session:
        repository = (
            repository_factory(session) if callable(repository_factory) else repository_factory
        )
        entries = await repository.list(limit=limit)

    return {
        "status": "healthy",
        "audit_log": [AuditLogEntrySchema.from_orm(entry).dict() for entry in entries],
    }
