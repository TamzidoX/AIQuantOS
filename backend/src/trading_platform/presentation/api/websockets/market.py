"""WebSocket endpoints for real-time market data and broker account sync."""

import asyncio
import json
import re
import time
from typing import Any
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from trading_platform.core.container import get_container
from trading_platform.infrastructure.mt5 import MT5Adapter, MT5ConnectionManager, MT5TerminalStatus
from trading_platform.security import TokenService

router = APIRouter()


async def _authenticate_account_websocket(websocket: WebSocket, account_id: str) -> bool:
    token = websocket.query_params.get("token")
    if not token:
        await websocket.send_json({"connected": False, "status": "authentication_failed", "message": "Missing WebSocket token."})
        await websocket.close(code=1008)
        return False

    container = get_container(websocket)
    try:
        payload = TokenService(container.settings).decode_access_token(token)
    except Exception:
        await websocket.send_json({"connected": False, "status": "authentication_failed", "message": "Invalid or expired WebSocket token."})
        await websocket.close(code=1008)
        return False

    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")
    try:
        account_uuid = UUID(account_id)
    except ValueError:
        await websocket.send_json({"connected": False, "status": "account_not_found", "message": "Invalid account id."})
        await websocket.close(code=1008)
        return False

    async with session_factory() as session:
        repository = repository_factory(session) if callable(repository_factory) else repository_factory
        account = await repository.get_by_id(account_uuid)

    if account is None or str(account.user_id) != str(payload.get("sub")):
        await websocket.send_json({"connected": False, "status": "account_not_found", "message": "Account not found for this user."})
        await websocket.close(code=1008)
        return False
    return True


@router.websocket("/market/{symbol}")
async def market_stream(websocket: WebSocket, symbol: str) -> None:
    """Stream mock/live tick data for a symbol."""
    await websocket.accept()
    container = get_container(websocket)
    mt5: MT5Adapter = container.resolve("mt5")
    await mt5.connect()
    try:
        while True:
            tick = await mt5.get_tick(symbol.upper())
            payload: dict[str, Any] = {
                "symbol": tick.symbol,
                "bid": tick.bid,
                "ask": tick.ask,
            }
            await websocket.send_text(json.dumps(payload))
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        pass


@router.websocket("/accounts/{account_id}")
async def account_stream(websocket: WebSocket, account_id: str) -> None:
    """Stream synchronized MT5 account state for a connected trading account."""
    await websocket.accept()
    if not await _authenticate_account_websocket(websocket, account_id):
        return
    container = get_container(websocket)
    manager: MT5ConnectionManager = container.resolve("mt5_manager")

    session = manager.get_session(account_id)
    if session is None or session.connection_status != MT5TerminalStatus.CONNECTED:
        await websocket.send_json({
            "connected": False,
            "status": "account_not_connected",
            "message": "Account session is not available. Connect the account through /api/v1/accounts/connect first.",
        })
        await websocket.close(code=1008)
        return

    try:
        await websocket.send_json({
            "connected": True,
            "broker": "mt5",
            "account": {
                "id": session.account_id,
                "server": session.broker_server,
                "login": session.account_number,
                "balance": session.balance or 0,
                "margin": session.margin or 0,
                "free_margin": session.free_margin or 0,
                "equity": session.equity or 0,
                "pnl": session.pnl or 0,
                "leverage": session.leverage or 0,
            },
            "tradable_pairs": session.tradable_pairs,
            "status": "connected",
            "message": "MetaTrader account stream established",
            "last_sync": session.login_time,
        })

        while True:
            await asyncio.sleep(2.0)
            try:
                session = manager.get_session(account_id)
                if session is None or session.connection_status != MT5TerminalStatus.CONNECTED:
                    raise RuntimeError("MT5 account session is no longer connected.")
                tick = await manager.get_tick("EURUSD", account_id=account_id)
                await websocket.send_json({
                    "connected": True,
                    "broker": "mt5",
                    "account": {
                        "id": session.account_id,
                        "server": session.broker_server,
                        "login": session.account_number,
                        "balance": session.balance or 0,
                        "margin": session.margin or 0,
                        "free_margin": session.free_margin or 0,
                        "equity": session.equity or 0,
                        "pnl": session.pnl or 0,
                        "leverage": session.leverage or 0,
                    },
                    "tradable_pairs": session.tradable_pairs,
                    "tick": {
                        "symbol": tick.symbol,
                        "bid": tick.bid,
                        "ask": tick.ask,
                    },
                    "status": "connected",
                    "message": "MetaTrader account connected",
                    "last_sync": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                })
            except WebSocketDisconnect:
                return
            except Exception as exc:
                try:
                    await websocket.send_json({
                        "connected": False,
                        "status": "disconnected",
                        "message": str(exc),
                    })
                except WebSocketDisconnect:
                    return
                await websocket.close(code=1011)
                return
    except WebSocketDisconnect:
        return
