"""Domain events for event-driven architecture."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4


@dataclass(frozen=True, slots=True)
class DomainEvent:
    """Base domain event."""

    event_id: UUID = field(default_factory=uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True, slots=True)
class OrderSubmitted(DomainEvent):
    """Emitted when an order is submitted for execution."""

    order_id: UUID = field(default_factory=uuid4)
    account_id: UUID = field(default_factory=uuid4)
    symbol: str = ""


@dataclass(frozen=True, slots=True)
class TradeExecuted(DomainEvent):
    """Emitted when a trade is filled."""

    order_id: UUID = field(default_factory=uuid4)
    fill_price: float = 0.0
    fill_quantity: float = 0.0
