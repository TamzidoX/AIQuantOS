"""Trading, strategy, and risk endpoints for Phase 2+."""

from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from trading_platform.core.config import get_settings
from trading_platform.core.logging import get_logger
from trading_platform.domain.events import OrderSubmitted
from trading_platform.models.core import Account, Order as OrderModel, User
from trading_platform.monitoring.service import log_audit, record_metric
from trading_platform.presentation.dependencies import get_current_user, get_di_container
from trading_platform.presentation.schemas.core import OrderRequestSchema
from trading_platform.risk import RiskManager
from trading_platform.strategies.engine import StrategyEngine

router = APIRouter(prefix="/trading", tags=["trading"])
logger = get_logger("trading")


class StrategyUpdatePayload(BaseModel):
    """Request model for browser-driven strategy configuration."""

    name: str = Field(min_length=1)
    enabled: bool = True
    parameters: dict[str, float] = Field(default_factory=dict)


class SettingsUpdatePayload(BaseModel):
    """Request model for browser-driven runtime settings."""

    trading_mode: str = "paper"
    live_trading_enabled: bool = False
    risk_limit: float = 1000.0
    max_concurrent_trades: int = 3
    max_symbol_exposure: float = 0.2
    ai_provider: str = "gemini"
    ai_api_key: str = ""
    ai_base_url: str = ""
    ai_model: str = ""
    ai_enabled: bool = False


@router.get("/strategies")
async def list_strategies() -> dict[str, Any]:
    """Return the active strategy catalog for the UI."""
    engine = StrategyEngine()
    return {"strategies": engine._strategies}


@router.get("/overview")
async def trading_overview() -> dict[str, Any]:
    """Return a portfolio snapshot and watchlist for the desktop shell."""
    settings = get_settings()
    engine = StrategyEngine()
    signals = engine.evaluate("EURUSD", {"price": 1.095, "moving_average": 1.097})
    logger.info("Serving trading overview in %s mode", settings.effective_trading_mode.value)
    return {
        "mode": settings.effective_trading_mode.value,
        "account": {
            "balance": 125000.0,
            "equity": 127440.0,
            "margin": 18600.0,
            "free_margin": 108840.0,
            "leverage": 5.0,
        },
        "positions": [
            {"symbol": "EURUSD", "side": "long", "volume": 0.1, "pnl": 24.5},
            {"symbol": "XAUUSD", "side": "short", "volume": 0.05, "pnl": -8.2},
        ],
        "watchlist": [
            {"symbol": "EURUSD", "price": 1.095, "change": 0.42},
            {"symbol": "USDJPY", "price": 158.72, "change": -0.18},
            {"symbol": "BTCUSD", "price": 67124.0, "change": 1.1},
        ],
        "signals": [
            {
                "symbol": signal.symbol,
                "direction": signal.direction,
                "confidence": signal.confidence,
                "reason": signal.reason,
            }
            for signal in signals
        ],
    }


@router.post("/risk/check")
async def risk_check(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate a hypothetical order against the risk engine."""
    settings = get_settings()
    manager = RiskManager(settings)
    quantity = float(payload.get("quantity", 0))
    notional = float(payload.get("notional", 0))
    result = manager.validate_order(quantity, notional)
    return {"approved": result.approved, "reason": result.reason}


@router.get("/analytics/performance")
async def performance_metrics() -> dict[str, Any]:
    """Return analytics metrics for the desktop dashboard."""
    engine = StrategyEngine()
    return engine.get_performance_metrics()


@router.get("/journal")
async def trading_journal(q: str | None = None) -> dict[str, Any]:
    """Return trade-journal entries for the browser-based review panel."""
    engine = StrategyEngine()
    entries = engine.get_journal_entries(q)
    return {"entries": entries, "total": len(entries)}


@router.put("/strategies")
async def update_strategy(payload: StrategyUpdatePayload) -> dict[str, Any]:
    """Persist strategy configuration updates from the browser UI."""
    engine = StrategyEngine()
    updated = False
    for strategy in engine._strategies:
        if strategy.get("name") == payload.name:
            strategy["enabled"] = payload.enabled
            strategy["parameters"] = payload.parameters
            updated = True
            break
    if not updated:
        engine._strategies.append(
            {"name": payload.name, "enabled": payload.enabled, "parameters": payload.parameters}
        )
    return {"strategies": engine._strategies}


@router.get("/settings")
async def get_runtime_settings(container=Depends(get_di_container)) -> dict[str, Any]:
    """Return browser-configurable runtime settings from persistent storage."""
    settings = container.resolve("settings")
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("platform_settings_repository")

    async with session_factory() as session:
        repository = (
            repository_factory(session) if callable(repository_factory) else repository_factory
        )
        persisted = {
            "trading_mode": await repository.get("trading_mode"),
            "live_trading_enabled": await repository.get("live_trading_enabled"),
            "risk_limit": await repository.get("risk_limit"),
            "max_concurrent_trades": await repository.get("max_concurrent_trades"),
            "max_symbol_exposure": await repository.get("max_symbol_exposure"),
            "ai_provider": await repository.get("ai_provider"),
            "ai_api_key": await repository.get("ai_api_key"),
            "ai_base_url": await repository.get("ai_base_url"),
            "ai_model": await repository.get("ai_model"),
            "ai_enabled": await repository.get("ai_enabled"),
        }
        await session.commit()

    requested_mode = str(persisted.get("trading_mode") or settings.effective_trading_mode.value).strip().lower()
    if requested_mode == "live" and not settings.can_use_live_trading:
        requested_mode = "paper"

    live_enabled = bool(persisted.get("live_trading_enabled") or settings.live_trading_enabled)
    if not settings.can_use_live_trading:
        live_enabled = False

    return {
        "trading_mode": requested_mode,
        "live_trading_enabled": live_enabled,
        "live_trading_available": settings.can_use_live_trading,
        "risk_limit": float(persisted.get("risk_limit") or 1000.0),
        "max_concurrent_trades": int(persisted.get("max_concurrent_trades") or 3),
        "max_symbol_exposure": float(persisted.get("max_symbol_exposure") or 0.2),
        "ai_provider": str(persisted.get("ai_provider") or "gemini"),
        "ai_api_key": str(persisted.get("ai_api_key") or ""),
        "ai_base_url": str(persisted.get("ai_base_url") or ""),
        "ai_model": str(persisted.get("ai_model") or ""),
        "ai_enabled": bool(persisted.get("ai_enabled") or False),
    }


@router.put("/settings")
async def update_runtime_settings(
    payload: SettingsUpdatePayload,
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Persist browser-driven trading settings in a safe, observable form."""
    settings = container.resolve("settings")
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("platform_settings_repository")

    async with session_factory() as session:
        repository = (
            repository_factory(session) if callable(repository_factory) else repository_factory
        )
        if repository is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Settings repository unavailable",
            )

        before_payload = {
            "trading_mode": await repository.get("trading_mode"),
            "live_trading_enabled": await repository.get("live_trading_enabled"),
            "risk_limit": await repository.get("risk_limit"),
            "max_concurrent_trades": await repository.get("max_concurrent_trades"),
            "max_symbol_exposure": await repository.get("max_symbol_exposure"),
            "ai_provider": await repository.get("ai_provider"),
            "ai_api_key": await repository.get("ai_api_key"),
            "ai_base_url": await repository.get("ai_base_url"),
            "ai_model": await repository.get("ai_model"),
            "ai_enabled": await repository.get("ai_enabled"),
        }

        requested_mode = str(payload.trading_mode).strip().lower()
        if requested_mode == "live" and not settings.can_use_live_trading:
            requested_mode = "paper"
        live_enabled = bool(payload.live_trading_enabled) and settings.can_use_live_trading

        persisted_payload = {
            "trading_mode": requested_mode,
            "live_trading_enabled": live_enabled,
            "risk_limit": payload.risk_limit,
            "max_concurrent_trades": payload.max_concurrent_trades,
            "max_symbol_exposure": payload.max_symbol_exposure,
            "ai_provider": payload.ai_provider,
            "ai_api_key": payload.ai_api_key,
            "ai_base_url": payload.ai_base_url,
            "ai_model": payload.ai_model,
            "ai_enabled": payload.ai_enabled,
        }
        for key, value in persisted_payload.items():
            await repository.save(key, value)
        await session.commit()

    logger.info("Persisted runtime settings: %s", persisted_payload)
    record_metric(container, "settings_updates", 1.0)
    await log_audit(
        container,
        actor_id=None,
        action="update_platform_settings",
        resource="platform_settings",
        resource_id=None,
        before=before_payload,
        after=persisted_payload,
    )

    return {
        "trading_mode": requested_mode,
        "live_trading_enabled": live_enabled,
        "live_trading_available": settings.can_use_live_trading,
        "risk_limit": payload.risk_limit,
        "max_concurrent_trades": payload.max_concurrent_trades,
        "max_symbol_exposure": payload.max_symbol_exposure,
        "ai_provider": payload.ai_provider,
        "ai_api_key": payload.ai_api_key,
        "ai_base_url": payload.ai_base_url,
        "ai_model": payload.ai_model,
        "ai_enabled": payload.ai_enabled,
        "effective_mode": settings.effective_trading_mode.value,
    }


@router.post("/signals")
async def generate_signals(payload: dict[str, Any]) -> dict[str, Any]:
    """Generate strategy signals for a market snapshot."""
    engine = StrategyEngine()
    signals = engine.evaluate(payload.get("symbol", "EURUSD"), payload.get("market_data", {}))
    return {"signals": [signal.__dict__ for signal in signals]}


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def place_order(
    req: OrderRequestSchema,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, str]:
    """Place an order: persist then publish OrderSubmitted event (paper mode)."""
    SessionLocal = container.resolve("sessionmaker")
    order_repo_factory = container.resolve("order_repo_factory")
    account_repo_factory = container.resolve("account_repo_factory")
    event_bus = container.resolve("event_bus")
    settings = container.resolve("settings")

    # pre-trade risk validation
    try:
        from trading_platform.risk import RiskManager

        rm = RiskManager(settings)
        quantity = float(req.volume)
        notional = float((req.price or 0.0) * req.volume)
        result = rm.validate_order(quantity, notional)
        if not result.approved:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Risk rejected: {result.reason}",
            )
        if settings.effective_trading_mode.value == "live":
            rm.assert_live_trading_allowed()
    except HTTPException:
        raise
    except Exception:
        logger.exception("Risk check failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Risk validation failed",
        ) from None

    async with SessionLocal() as session:
        try:
            account_repo = account_repo_factory(session)
            account = await account_repo.get_by_id(req.account_id)
            if account is None or account.user_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Account not found or not owned by current user",
                )

            order = OrderModel(
                id=uuid4(),
                account_id=req.account_id,
                user_id=current_user.id,
                instrument_id=req.instrument_id,
                side=req.side,
                type=req.type,
                price=req.price,
                volume=req.volume,
                status="pending",
            )
            repo = order_repo_factory(session)
            await repo.save(order)
            await session.commit()

            record_metric(container, "orders_placed", 1.0)
            await log_audit(
                container,
                actor_id=current_user.id,
                action="place_order",
                resource="order",
                resource_id=order.id,
                after={
                    "account_id": str(order.account_id),
                    "instrument_id": str(order.instrument_id),
                    "side": order.side,
                    "type": order.type,
                    "price": float(order.price) if order.price is not None else None,
                    "volume": float(order.volume),
                    "status": order.status,
                },
            )

            evt = OrderSubmitted(
                order_id=order.id,
                account_id=order.account_id,
                symbol=str(order.instrument_id),
            )
            await event_bus.publish(evt)

            return {"order_id": str(order.id)}
        except HTTPException:
            await session.rollback()
            raise
        except Exception as exc:  # pragma: no cover - catch for robustness
            await session.rollback()
            logger.exception("Failed to place order: %s", exc)
            raise HTTPException(status_code=500, detail="Failed to place order") from exc


@router.get("/orders/{order_id}")
async def get_order(
    order_id: UUID,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Return a single order owned by the authenticated user."""
    session_factory = container.resolve("sessionmaker")
    order_repo_factory = container.resolve("order_repo_factory")

    async with session_factory() as session:
        repository = (
            order_repo_factory(session)
            if callable(order_repo_factory)
            else order_repo_factory
        )
        order = await repository.get_by_id(order_id)

    if order is None or order.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    return {
        "id": order.id,
        "account_id": order.account_id,
        "user_id": order.user_id,
        "instrument_id": order.instrument_id,
        "side": order.side,
        "type": order.type,
        "price": float(order.price) if order.price is not None else None,
        "volume": float(order.volume),
        "status": order.status,
        "placed_at": order.placed_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
        "meta": order.meta,
    }
