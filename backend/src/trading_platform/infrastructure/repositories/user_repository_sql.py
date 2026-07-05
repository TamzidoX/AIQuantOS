"""SQL implementation of user persistence using async SQLAlchemy."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from trading_platform.domain.repositories import UserRepository
from trading_platform.models.core import User


class SqlUserRepository(UserRepository):
    """Async SQL-backed implementation of UserRepository."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: UUID) -> Optional[User]:
        statement = select(User).where(User.id == user_id)
        result = await self._session.execute(statement)
        return result.scalars().first()

    async def get_by_email(self, email: str) -> Optional[User]:
        statement = select(User).where(User.email == email)
        result = await self._session.execute(statement)
        return result.scalars().first()

    async def save(self, user: User) -> User:
        self._session.add(user)
        await self._session.flush()
        return user
