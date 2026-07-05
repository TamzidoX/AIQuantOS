"""Market data ingestion and normalization module."""

from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True, slots=True)
class Bar:
    """OHLCV bar for a trading symbol."""

    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    timestamp: datetime

    @classmethod
    def from_ohlcv(
        cls,
        symbol: str,
        open_: float,
        high: float,
        low: float,
        close: float,
        volume: float,
    ) -> "Bar":
        """Create a bar with current UTC timestamp."""
        return cls(
            symbol=symbol,
            open=open_,
            high=high,
            low=low,
            close=close,
            volume=volume,
            timestamp=datetime.now(UTC),
        )
