"""Strategy and backtest endpoints for Phase 4."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from trading_platform.backtesting import BacktestEngine
from trading_platform.core.config import get_settings
from trading_platform.domain.events import TradeExecuted
from trading_platform.infrastructure.gemini import GeminiClient
from trading_platform.models.core import (
    BacktestRun,
    Strategy,
    StrategyConfig,
    StrategyVersion,
    User,
)
from trading_platform.presentation.dependencies import get_current_user, get_di_container

router = APIRouter(prefix="/strategies", tags=["strategies"])


class StrategyCreateRequest(BaseModel):
    name: str = Field(min_length=1)
    description: str | None = None
    is_active: bool = True


class StrategyResponse(BaseModel):
    id: UUID
    version_id: UUID
    name: str
    description: str | None
    is_active: bool
    owner_id: UUID
    created_at: str


class BacktestRequest(BaseModel):
    strategy_version_id: UUID
    params: dict[str, Any] = Field(default_factory=dict)


class BacktestResponse(BaseModel):
    backtest_id: UUID
    status: str
    strategy_id: UUID
    strategy_version_id: UUID
    result_summary: dict[str, Any]


class AIAnalyzeRequest(BaseModel):
    symbol: str = Field(min_length=1)
    context: str | None = None


@router.get("", response_model=list[StrategyResponse])
async def list_strategies(current_user: User = Depends(get_current_user), container=Depends(get_di_container)) -> list[StrategyResponse]:
    session_factory = container.resolve("sessionmaker")

    async with session_factory() as session:
        result = await session.execute(select(Strategy).where(Strategy.owner_id == current_user.id))
        strategies = result.scalars().all()

    return [
        StrategyResponse(
            id=strategy.id,
            name=strategy.name,
            description=strategy.description,
            is_active=strategy.is_active,
            owner_id=strategy.owner_id,
            created_at=strategy.created_at.isoformat(),
        )
        for strategy in strategies
    ]


@router.post("", response_model=StrategyResponse, status_code=status.HTTP_201_CREATED)
async def create_strategy(
    payload: StrategyCreateRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> StrategyResponse:
    session_factory = container.resolve("sessionmaker")

    async with session_factory() as session:
        strategy = Strategy(
            id=uuid4(),
            name=payload.name,
            description=payload.description,
            owner_id=current_user.id,
            is_active=payload.is_active,
        )
        version = StrategyVersion(
            id=uuid4(),
            strategy_id=strategy.id,
            version=1,
            artifact_ref=None,
        )
        config = StrategyConfig(
            id=uuid4(),
            strategy_version_id=version.id,
            config={},
        )
        session.add_all([strategy, version, config])
        await session.commit()

    return StrategyResponse(
        id=strategy.id,
        version_id=version.id,
        name=strategy.name,
        description=strategy.description,
        is_active=strategy.is_active,
        owner_id=strategy.owner_id,
        created_at=strategy.created_at.isoformat(),
    )


@router.post("/{strategy_id}/backtest", response_model=BacktestResponse, status_code=status.HTTP_202_ACCEPTED)
async def run_backtest(
    strategy_id: UUID,
    payload: BacktestRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> BacktestResponse:
    session_factory = container.resolve("sessionmaker")

    async with session_factory() as session:
        strategy = await session.get(Strategy, strategy_id)
        if strategy is None or strategy.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found")

        version = await session.get(StrategyVersion, payload.strategy_version_id)
        if version is None or version.strategy_id != strategy.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid strategy version")

        engine = BacktestEngine()
        bars = [float(i) for i in range(1, 11)]
        result = engine.run(strategy.name, bars)

        backtest = BacktestRun(
            id=uuid4(),
            strategy_version_id=version.id,
            user_id=current_user.id,
            params=payload.params,
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            status="completed",
            result_summary={
                "strategy_name": result.strategy_name,
                "total_return": result.total_return,
                "sharpe_ratio": result.sharpe_ratio,
                "max_drawdown": result.max_drawdown,
                "trades": result.trades,
                "equity_curve": result.equity_curve,
            },
        )
        session.add(backtest)
        await session.commit()

    return BacktestResponse(
        backtest_id=backtest.id,
        status=backtest.status,
        strategy_id=strategy.id,
        strategy_version_id=version.id,
        result_summary=backtest.result_summary,
    )


@router.post("/analyze")
async def analyze_market(
    payload: AIAnalyzeRequest,
    container=Depends(get_di_container),
) -> dict[str, Any]:
    gemini = container.resolve("gemini")
    if not isinstance(gemini, GeminiClient):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="AI service unavailable")

    analyzer = gemini
    analysis = await analyzer.generate(
        f"Provide a market analysis for {payload.symbol}. Context: {payload.context or 'none'}"
    )
    return {"symbol": payload.symbol, "analysis": analysis}
