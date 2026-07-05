"""Trading strategy definitions and registry."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Signal:
    """Strategy output signal."""

    symbol: str
    action: str
    strength: float


class Strategy(ABC):
    """Base class for all trading strategies."""

    name: str = "base"

    @abstractmethod
    def evaluate(self, symbol: str, price: float) -> Signal | None:
        """Evaluate market data and return signal if any."""
