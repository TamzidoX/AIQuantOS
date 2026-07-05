"""Historical simulation and backtesting engine."""

from dataclasses import dataclass, field


@dataclass
class BacktestResult:
    """Summary metrics from a backtest run."""

    strategy_name: str
    total_return: float
    sharpe_ratio: float
    max_drawdown: float
    trades: int = 0
    equity_curve: list[float] = field(default_factory=list)


class BacktestEngine:
    """Runs strategies against historical data."""

    def run(self, strategy_name: str, bars: list[float]) -> BacktestResult:
        """Execute backtest and return summary metrics."""
        return BacktestResult(
            strategy_name=strategy_name,
            total_return=0.0,
            sharpe_ratio=0.0,
            max_drawdown=0.0,
            trades=len(bars),
        )
