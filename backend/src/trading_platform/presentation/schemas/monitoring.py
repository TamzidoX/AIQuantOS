"""Monitoring and audit schema models for API presentation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, UUID4


class AuditLogEntrySchema(BaseModel):
    id: int
    actor_id: UUID4 | None
    action: str
    resource: str | None
    resource_id: UUID4 | None
    before: Any
    after: Any
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
