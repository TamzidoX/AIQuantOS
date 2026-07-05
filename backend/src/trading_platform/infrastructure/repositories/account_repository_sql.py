"""SQL implementation of trading account persistence using async SQLAlchemy."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from trading_platform.domain.repositories import AccountRepository
from trading_platform.models.core import Account


class SqlAccountRepository(AccountRepository):
    """Async SQL-backed implementation of AccountRepository."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_user(self, user_id: UUID) -> list[Account]:
        statement = select(Account).where(Account.user_id == user_id)
        result = await self._session.execute(statement)
        return result.scalars().all()

    async def get_by_id(self, account_id: UUID) -> Optional[Account]:
        statement = select(Account).where(Account.id == account_id)
        result = await self._session.execute(statement)
        return result.scalars().first()

    async def save(self, account: Account) -> Account:
        self._session.add(account)
        await self._session.flush()
        return account

    async def delete(self, account_id: UUID) -> None:
        statement = select(Account).where(Account.id == account_id)
        result = await self._session.execute(statement)
        account = result.scalars().first()
        if account is not None:
            await self._session.delete(account)
            await self._session.flush()
