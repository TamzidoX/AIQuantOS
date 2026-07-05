"""Domain entities representing core business objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4


class OrderSide(StrEnum):
    """Trade direction."""

    BUY = "buy"
    SELL = "sell"


class OrderType(StrEnum):
    """Supported order types."""

    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"


class OrderStatus(StrEnum):
    """Lifecycle status of an order."""

    PENDING = "pending"
    SUBMITTED = "submitted"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class Order:
    """Immutable order entity."""

    id: UUID
    account_id: UUID
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    status: OrderStatus
    price: float | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def create(
        cls,
        *,
        account_id: UUID,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: float,
        price: float | None = None,
    ) -> "Order":
        """Factory for new pending orders."""
        return cls(
            id=uuid4(),
            account_id=account_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            status=OrderStatus.PENDING,
        )


@dataclass(frozen=True, slots=True)
class DeveloperProfile:
    """Editable public profile for the platform developer page."""

    name: str
    role: str
    summary: str
    skills: list[str] = field(default_factory=list)
    research_interests: list[str] = field(default_factory=list)
    social_links: dict[str, str] = field(default_factory=dict)
    email: str = ""
    website: str = ""
    github: str = ""
    linkedin: str = ""
    portfolio: list[dict[str, Any]] = field(default_factory=list)
