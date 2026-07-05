# Strategy Development Guide

## Plugin Architecture

Strategies implement the `Strategy` base class in `trading_platform/strategies/`:

```python
class MyStrategy(Strategy):
    name = "my_ema_cross"

    def evaluate(self, symbol: str, price: float) -> Signal | None:
        ...
```

Register via strategy registry API; enable/configure from browser UI.

## Built-In Indicator Library (Phase 4)

EMA, SMA, VWAP, MACD, RSI, Bollinger Bands, ATR, SuperTrend, and composable pipelines via pandas-ta.

## Multi-Timeframe Confluence

The MTF engine aligns signals across MN, W1, D1, H4, H1, M30, M15, M5, M1:

- Trend alignment score
- Structure alignment (BOS/CHOCH hooks)
- Momentum alignment
- Higher-TF confirmation + lower-TF execution trigger
- Confluence score 0-100 gates order submission

## SMC / ICT Analytical Rules

Implemented as configurable detectors (not proprietary claims):

- Fair Value Gap (FVG)
- Order Block Detection
- Break of Structure (BOS)
- Change of Character (CHOCH)
- Premium/Discount zones
- Liquidity sweep detection

## Testing Strategies

1. Unit test signal logic with synthetic bars
2. Backtest via `POST /api/v1/strategies/{id}/backtest`
3. Forward test on paper with live feed
4. Review journal and analytics before any live consideration
