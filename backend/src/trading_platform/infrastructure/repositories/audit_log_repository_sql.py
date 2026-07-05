"""SQL implementation of audit log persistence using async SQLAlchemy."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from trading_platform.domain.repositories import AuditLogRepository
from trading_platform.models.core import AuditLog


class SqlAuditLogRepository(AuditLogRepository):
    """Async SQL-backed implementation of audit log persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def log(
        self,
        actor_id: UUID | None,
        action: str,
        resource: str | None,
        resource_id: UUID | None,
        before: Any = None,
        after: Any = None,
    ) -> AuditLog:
        entry = AuditLog(
            actor_id=actor_id,
            action=action,
            resource=resource,
            resource_id=resource_id,
            before=before or {},
            after=after or {},
        )
        self._session.add(entry)
        await self._session.flush()
        return entry

    async def list(self, limit: int = 50) -> list[AuditLog]:
        statement = select(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit)
        result = await self._session.execute(statement)
        return result.scalars().all()
