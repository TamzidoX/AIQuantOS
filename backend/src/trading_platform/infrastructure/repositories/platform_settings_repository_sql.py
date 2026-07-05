"""SQL-backed implementation of platform settings persistence."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from trading_platform.domain.repositories import PlatformSettingsRepository
from trading_platform.models.core import PlatformSetting


class SqlPlatformSettingsRepository(PlatformSettingsRepository):
    """Persist runtime settings in the relational database."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, key: str) -> Any | None:
        """Read a stored setting by key."""
        statement = select(PlatformSetting).where(PlatformSetting.key == key)
        result = await self._session.execute(statement)
        setting = result.scalars().first()
        return None if setting is None else setting.value

    async def save(self, key: str, value: Any) -> Any:
        """Create or update a persisted setting value."""
        statement = select(PlatformSetting).where(PlatformSetting.key == key)
        result = await self._session.execute(statement)
        setting = result.scalars().first()
        if setting is None:
            setting = PlatformSetting(key=key, value=value)
            self._session.add(setting)
        else:
            setting.value = value
        await self._session.flush()
        return setting.value
