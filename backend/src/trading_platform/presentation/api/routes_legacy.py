"""FastAPI router skeleton for core platform endpoints."""
from __future__ import annotations

import logging
from fastapi import APIRouter, HTTPException, status

from ..schemas.core import (
    AccountSchema,
    BacktestRequestSchema,
    CandleSchema,
    InstrumentSchema,
    JournalEntrySchema,
    OrderRequestSchema,
    StrategySchema,
    UserSchema,
)

router = APIRouter(prefix="/api/v1")
logger = logging.getLogger("trading_platform.api")


@router.post("/auth/login")
async def login(payload: dict):
    """Authenticate user and return JWT token. Implementation pending."""
    logger.debug("login called")
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Authentication endpoint not implemented")


@router.get("/users/me", response_model=UserSchema)
async def get_me():
    """Return current authenticated user profile."""
    logger.debug("get_me called")
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Not implemented")


@router.post("/accounts", status_code=status.HTTP_201_CREATED)
async def create_account(payload: AccountSchema):
    logger.debug("create_account called: %s", payload)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Not implemented")


@router.get("/accounts")
async def list_accounts():
    logger.debug("list_accounts called")
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Not implemented")


@router.get("/instruments")
async def search_instruments(q: str | None = None):
    logger.debug("search_instruments q=%s", q)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Not implemented")


@router.get("/candles")
async def get_candles(instrument_id: str, tf: str, start: str | None = None, end: str | None = None):
    logger.debug("get_candles %s %s %s %s", instrument_id, tf, start, end)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Not implemented")


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def place_order(req: OrderRequestSchema):
    logger.debug("place_order %s", req)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Order placement not implemented")


@router.get("/orders/{order_id}")
async def get_order(order_id: str):
    logger.debug("get_order %s", order_id)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Not implemented")


@router.get("/trades/{trade_id}")
async def get_trade(trade_id: str):
    logger.debug("get_trade %s", trade_id)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Not implemented")


@router.post("/strategies", status_code=status.HTTP_201_CREATED)
async def register_strategy(s: StrategySchema):
    logger.debug("register_strategy %s", s)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Not implemented")


@router.post("/backtests", status_code=status.HTTP_202_ACCEPTED)
async def start_backtest(req: BacktestRequestSchema):
    logger.debug("start_backtest %s", req)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Backtest service not implemented")


@router.get("/journal")
async def query_journal():
    logger.debug("query_journal called")
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Not implemented")
