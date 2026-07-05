"""Report generation module."""

from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True, slots=True)
class Report:
    """Generated trading report."""

    title: str
    content: str
    generated_at: datetime

    @classmethod
    def generate_daily_summary(cls, trades: int, pnl: float) -> "Report":
        """Generate a daily trading summary report."""
        content = f"Daily Summary: {trades} trades, P&L: {pnl:.2f}"
        return cls(title="Daily Trading Summary", content=content, generated_at=datetime.now(UTC))
