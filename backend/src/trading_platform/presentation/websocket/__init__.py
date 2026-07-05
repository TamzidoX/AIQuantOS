"""WebSocket endpoints for real-time market and portfolio updates."""

import asyncio
import json
from datetime import UTC, datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from trading_platform.core.logging import get_logger

router = APIRouter(tags=["websocket"])
logger = get_logger(__name__)


@router.websocket("/ws/market")
async def market_stream(websocket: WebSocket) -> None:
    """Stream heartbeat market updates; full feed in Phase 2."""
    await websocket.accept()
    logger.info("websocket_market_connected")
    try:
        while True:
            payload = {
                "type": "heartbeat",
                "timestamp": datetime.now(UTC).isoformat(),
                "message": "Market stream active",
            }
            await websocket.send_text(json.dumps(payload))
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        logger.info("websocket_market_disconnected")
