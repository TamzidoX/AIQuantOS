"""Tests for risk management."""

import pytest

from trading_platform.core.config import Settings
from trading_platform.core.exceptions import LiveTradingDisabledError, ValidationError
from trading_platform.risk import RiskManager


def test_risk_manager_rejects_zero_quantity() -> None:
    """Orders with zero quantity must be rejected."""
    manager = RiskManager(Settings())
    with pytest.raises(ValidationError):
        manager.validate_order(quantity=0, notional=0)


def test_live_trading_guard_raises_when_disabled() -> None:
    """Live trading guard must block when disabled."""
    manager = RiskManager(Settings())
    with pytest.raises(LiveTradingDisabledError):
        manager.assert_live_trading_allowed()
