"""Domain value objects."""

from dataclasses import dataclass

from trading_platform.core.exceptions import ValidationError


@dataclass(frozen=True, slots=True)
class Money:
    """Monetary amount with currency."""

    amount: float
    currency: str = "USD"

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValidationError("Money amount cannot be negative")
        if not self.currency or len(self.currency) != 3:
            raise ValidationError("Currency must be a 3-letter ISO code")


@dataclass(frozen=True, slots=True)
class Symbol:
    """Trading instrument identifier."""

    code: str

    def __post_init__(self) -> None:
        if not self.code or len(self.code) < 1:
            raise ValidationError("Symbol code is required")
