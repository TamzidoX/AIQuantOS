"""Market data endpoints for Phase 3."""

from datetime import datetime, UTC
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from trading_platform.infrastructure.mt5 import MT5Adapter
from trading_platform.presentation.dependencies import get_current_user, get_di_container
from trading_platform.presentation.schemas.core import CandleSchema, InstrumentSchema

router = APIRouter(prefix="", tags=["market"])


class SymbolSearchResponse(BaseModel):
    symbols: list[InstrumentSchema]


class CandleQueryParams(BaseModel):
    instrument_id: UUID
    tf: str = Field(min_length=1)
    start: datetime | None = None
    end: datetime | None = None


@router.get("/symbols", response_model=SymbolSearchResponse)
async def search_symbols(q: str | None = None) -> SymbolSearchResponse:
    """Search symbols available for market data."""
    symbols = [
        {"id": uuid4(), "symbol": "EURUSD", "exchange": "MT5", "asset_class": "forex"},
        {"id": uuid4(), "symbol": "USDJPY", "exchange": "MT5", "asset_class": "forex"},
        {"id": uuid4(), "symbol": "BTCUSD", "exchange": "MT5", "asset_class": "crypto"},
    ]
    if q:
        filtered = [sym for sym in symbols if q.upper() in sym["symbol"] or q.lower() in sym["exchange"].lower()]
        symbols = filtered
    return SymbolSearchResponse(symbols=[InstrumentSchema(**sym) for sym in symbols])


@router.get("/symbols/{symbol}/bars")
async def get_symbol_bars(symbol: str, tf: str = "1m", limit: int = 20) -> dict[str, Any]:
    """Return synthetic historical OHLC bars for a symbol."""
    now = datetime.now(UTC)
    bars = []
    for i in range(limit):
        bars.append(
            {
                "instrument_id": str(uuid4()),
                "time": (now.replace(microsecond=0)).isoformat(),
                "tf": tf,
                "open": 1.0 + i * 0.001,
                "high": 1.0 + i * 0.0015,
                "low": 1.0 + i * 0.0005,
                "close": 1.0 + i * 0.0012,
                "volume": 1000.0 + i * 10.0,
            }
        )
    return {"symbol": symbol.upper(), "timeframe": tf, "bars": bars}


class WatchlistCreateRequest(BaseModel):
    name: str = Field(min_length=1)
    symbols: list[str] = Field(min_length=1)


@router.get("/watchlists")
async def list_watchlists(current_user=Depends(get_current_user)) -> dict[str, Any]:
    """Return a default watchlist for the authenticated user."""
    return {
        "user_id": str(current_user.id),
        "watchlists": [
            {
                "id": str(uuid4()),
                "name": "Default",
                "symbols": ["EURUSD", "USDJPY", "BTCUSD"],
            }
        ],
    }


@router.post("/watchlists", status_code=201)
async def create_watchlist(
    payload: WatchlistCreateRequest,
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    """Create a new user watchlist."""
    return {
        "id": str(uuid4()),
        "user_id": str(current_user.id),
        "name": payload.name,
        "symbols": payload.symbols,
    }
