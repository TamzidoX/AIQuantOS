"""CQRS command definitions."""

from dataclasses import dataclass
from uuid import UUID

from trading_platform.domain.entities import OrderSide, OrderType


@dataclass(frozen=True, slots=True)
class SubmitOrderCommand:
    """Command to submit a new order."""

    account_id: UUID
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: float | None = None
