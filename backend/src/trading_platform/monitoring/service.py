"""Operational monitoring helpers for metrics and audit logging."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from trading_platform.core.container import Container
from trading_platform.models.core import AuditLog
from trading_platform.monitoring import Metric, MetricsCollector


def record_metric(container: Container, name: str, amount: float = 1.0, unit: str = "count") -> Metric | None:
    """Increment a named metric in the application metrics collector."""
    if not container.has("metrics_collector"):
        return None

    collector = container.resolve("metrics_collector")
    if not isinstance(collector, MetricsCollector):
        return None

    return collector.increment(name=name, amount=amount, unit=unit)


async def log_audit(
    container: Container,
    actor_id: UUID | None,
    action: str,
    resource: str | None,
    resource_id: UUID | None,
    before: Any = None,
    after: Any = None,
) -> AuditLog | None:
    """Create an audit log record if the audit log repository is configured."""
    if not container.has("audit_log_repo_factory") or not container.has("sessionmaker"):
        return None

    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("audit_log_repo_factory")
    async with session_factory() as session:  # type: AsyncSession
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        try:
            audit_entry = await repository.log(
                actor_id=actor_id,
                action=action,
                resource=resource,
                resource_id=resource_id,
                before=before,
                after=after,
            )
            await session.commit()
            return audit_entry
        except SQLAlchemyError as exc:
            await session.rollback()
            container.logger.warning(
                "Audit log failed (%s): %s",
                type(exc).__name__,
                exc,
            )
            return None
        except Exception as exc:
            await session.rollback()
            container.logger.warning(
                "Audit log failed (%s): %s",
                type(exc).__name__,
                exc,
            )
            return None
