"""Pre-trade and post-trade risk management."""

from dataclasses import dataclass

from trading_platform.core.config import Settings
from trading_platform.core.exceptions import LiveTradingDisabledError, ValidationError


@dataclass(frozen=True, slots=True)
class RiskCheckResult:
    """Outcome of a risk validation."""

    approved: bool
    reason: str = ""


class RiskManager:
    """Enforces trading limits and live-trading guardrails."""

    def __init__(self, settings: Settings, max_order_size: float = 1_000_000.0) -> None:
        self._settings = settings
        self._max_order_size = max_order_size

    def validate_order(self, quantity: float, notional: float) -> RiskCheckResult:
        """Validate order against risk limits."""
        if quantity <= 0:
            raise ValidationError("Order quantity must be positive")
        if notional > self._max_order_size:
            return RiskCheckResult(approved=False, reason="Order exceeds max notional limit")
        return RiskCheckResult(approved=True)

    def assert_live_trading_allowed(self) -> None:
        """Raise if live trading is attempted while disabled."""
        if not self._settings.is_live_trading:
            raise LiveTradingDisabledError()
