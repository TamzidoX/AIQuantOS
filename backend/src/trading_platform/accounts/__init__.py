"""Trading account management."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4


class AccountType(StrEnum):
    """Supported account types."""

    PAPER = "paper"
    LIVE = "live"


@dataclass
class TradingAccount:
    """User trading account."""

    id: UUID
    name: str
    account_type: AccountType
    currency: str = "USD"
    balance: float = 100_000.0
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def create_paper(cls, name: str) -> "TradingAccount":
        """Create a new paper trading account."""
        return cls(id=uuid4(), name=name, account_type=AccountType.PAPER)
