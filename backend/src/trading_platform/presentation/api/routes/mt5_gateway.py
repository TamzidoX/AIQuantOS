"""Internal MT5 gateway endpoints for server-side live login."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from trading_platform.infrastructure.mt5 import MT5ConnectionError, MT5ConnectionManager
from trading_platform.presentation.dependencies import get_di_container

router = APIRouter(prefix="/mt5/gateway", tags=["mt5"])


class GatewaySessionRequest(BaseModel):
    account_id: str
    server: str
    login: str
    password: str


class GatewaySessionResponse(BaseModel):
    account_id: str
    account_number: str
    broker_server: str
    login_time: str | None = None
    connection_status: str = "connected"
    trade_allowed: bool = True
    balance: float = 0.0
    margin: float = 0.0
    free_margin: float = 0.0
    equity: float = 0.0
    pnl: float = 0.0
    leverage: int = 0
    tradable_pairs: list[str] = []
    terminal_info: dict[str, Any] = {}


@router.post("/sessions", response_model=GatewaySessionResponse)
async def create_gateway_session(
    payload: GatewaySessionRequest,
    container=Depends(get_di_container),
) -> GatewaySessionResponse:
    """Accept an internal live-login request and route it to the MT5 manager."""
    manager: MT5ConnectionManager = container.resolve("mt5_manager")
    try:
        session = await manager.connect_account_local(
            account_id=payload.account_id,
            server=payload.server,
            login=payload.login,
            password=payload.password,
        )
    except MT5ConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": str(exc.code.value if exc.code else "mt5_error"), "message": str(exc)},
        ) from exc

    return GatewaySessionResponse(
        account_id=session.account_id,
        account_number=session.account_number,
        broker_server=session.broker_server,
        login_time=session.login_time,
        connection_status=session.connection_status.value,
        trade_allowed=bool(session.trade_allowed),
        balance=float(session.balance or 0.0),
        margin=float(session.margin or 0.0),
        free_margin=float(session.free_margin or 0.0),
        equity=float(session.equity or 0.0),
        pnl=float(session.pnl or 0.0),
        leverage=int(session.leverage or 0),
        tradable_pairs=list(session.tradable_pairs),
        terminal_info=dict(session.terminal_info),
    )
