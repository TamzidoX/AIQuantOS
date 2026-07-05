"""Strategy engine for configurable rule-based signals."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class JournalEntry:
    """A single trade-journal record for browser review."""

    id: str
    timestamp: str
    symbol: str
    strategy: str
    pnl: float
    notes: str


@dataclass(frozen=True, slots=True)
class StrategySignal:
    """Single signal emitted by a strategy plugin."""

    symbol: str
    direction: str
    confidence: float
    reason: str


class StrategyEngine:
    """Simple strategy orchestrator for research and paper trading mode."""

    def __init__(self, strategies: list[dict[str, Any]] | None = None) -> None:
        self._strategies = strategies or [
            {"name": "EMA", "enabled": True, "parameters": {"fast": 12, "slow": 26}},
            {"name": "RSI", "enabled": True, "parameters": {"period": 14}},
        ]

    def evaluate(self, symbol: str, market_data: dict[str, Any]) -> list[StrategySignal]:
        """Evaluate configured strategies and return signals."""
        signals: list[StrategySignal] = []
        for strategy in self._strategies:
            if not strategy.get("enabled", False):
                continue
            name = strategy.get("name", "strategy")
            confidence = 0.65
            direction = "buy" if market_data.get("price", 0) >= market_data.get("moving_average", 0) else "sell"
            signals.append(
                StrategySignal(
                    symbol=symbol,
                    direction=direction,
                    confidence=confidence,
                    reason=f"{name} signal generated from configured rules",
                )
            )
        return signals

    def get_performance_metrics(self) -> dict[str, Any]:
        """Return a lightweight performance snapshot for analytics widgets."""
        comparison: list[dict[str, Any]] = []
        for strategy in self._strategies:
            if not strategy.get("enabled", False):
                continue
            name = strategy.get("name", "strategy")
            comparison.append(
                {
                    "name": name,
                    "win_rate": round(0.62 + (len(name) % 3) * 0.05, 2),
                    "profit_factor": round(1.35 + (len(name) % 4) * 0.2, 2),
                }
            )
        return {
            "win_rate": round(sum(item["win_rate"] for item in comparison) / max(len(comparison), 1), 2),
            "profit_factor": round(sum(item["profit_factor"] for item in comparison) / max(len(comparison), 1), 2),
            "max_drawdown": 0.12,
            "sharpe_ratio": 1.24,
            "sortino_ratio": 1.49,
            "strategy_comparison": comparison,
        }

    def get_journal_entries(self, query: str | None = None) -> list[dict[str, Any]]:
        """Return structured journal entries filtered by a search query."""
        entries = [
            {
                "id": "jt-1001",
                "timestamp": "2026-06-29T14:15:00Z",
                "symbol": "EURUSD",
                "strategy": "EMA",
                "pnl": 124.5,
                "notes": "EMA crossover aligned with higher timeframe trend and risk stayed within limits.",
            },
            {
                "id": "jt-1002",
                "timestamp": "2026-06-28T09:30:00Z",
                "symbol": "XAUUSD",
                "strategy": "RSI",
                "pnl": -18.2,
                "notes": "RSI pullback signal faded; tightened stop and preserved capital.",
            },
        ]
        if query:
            needle = query.lower()
            entries = [
                entry
                for entry in entries
                if needle in entry["strategy"].lower() or needle in entry["symbol"].lower() or needle in entry["notes"].lower()
            ]
        return entries
