"""Order execution engine with paper/live routing."""

from trading_platform.core.config import Settings
from trading_platform.domain.entities import Order, OrderStatus
from trading_platform.risk import RiskManager


class ExecutionEngine:
    """Routes orders to paper or live execution backends."""

    def __init__(self, settings: Settings, risk_manager: RiskManager) -> None:
        self._settings = settings
        self._risk = risk_manager

    async def submit(self, order: Order) -> Order:
        """Submit order after risk checks."""
        self._risk.validate_order(order.quantity, order.quantity * (order.price or 1.0))
        if self._settings.is_live_trading:
            self._risk.assert_live_trading_allowed()
        return Order(
            id=order.id,
            account_id=order.account_id,
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=order.quantity,
            price=order.price,
            status=OrderStatus.SUBMITTED,
            created_at=order.created_at,
        )
