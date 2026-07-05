"""AI insights and research endpoints."""

from typing import Any

from fastapi import APIRouter

from trading_platform.core.logging import get_logger

router = APIRouter(prefix="/ai", tags=["ai"])
logger = get_logger("ai")


@router.get("/insights")
async def ai_insights() -> dict[str, Any]:
    """Return safe AI guidance for research and risk review."""
    logger.info("Serving AI insights for dashboard")
    return {
        "summary": "Market structure remains neutral; confirm trend alignment before entry.",
        "risk_note": "AI guidance never bypasses risk controls or live-trading guardrails.",
        "suggested_actions": [
            "Review higher timeframe trend alignment",
            "Confirm volatility and spread filters",
            "Reassess daily drawdown exposure",
        ],
    }
