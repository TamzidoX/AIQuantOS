"""SQL implementation of the OrderRepository using async SQLAlchemy."""
from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from trading_platform.domain.repositories import OrderRepository
from trading_platform.models.core import Order as OrderModel


class SqlOrderRepository(OrderRepository):
    """Async SQL-backed implementation of OrderRepository.

    This implementation expects the `Order` domain entity to be compatible
    with the `OrderModel` ORM. Adapt mapping as needed in domain->orm adapters.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, order: OrderModel) -> OrderModel:
        self._session.add(order)
        await self._session.flush()
        return order

    async def get_by_id(self, order_id: UUID) -> Optional[OrderModel]:
        q = select(OrderModel).where(OrderModel.id == order_id)
        result = await self._session.execute(q)
        return result.scalars().first()
