"""Portfolio aggregation and P&L tracking."""

from dataclasses import dataclass, field
from uuid import UUID


@dataclass
class Position:
    """Open position in a symbol."""

    account_id: UUID
    symbol: str
    quantity: float
    average_price: float


@dataclass
class Portfolio:
    """Collection of positions for an account."""

    account_id: UUID
    cash: float
    positions: list[Position] = field(default_factory=list)

    @property
    def equity(self) -> float:
        """Total equity including mark-to-market positions."""
        positions_value = sum(p.quantity * p.average_price for p in self.positions)
        return self.cash + positions_value
