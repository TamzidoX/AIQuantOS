import pytest
import asyncio

from uuid import uuid4

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from trading_platform.models.base import Base
from trading_platform.models.core import Order as OrderModel
from trading_platform.infrastructure.repositories.order_repository_sql import SqlOrderRepository
from trading_platform.risk import RiskManager
from trading_platform.core.exceptions import LiveTradingDisabledError


@pytest.mark.asyncio
async def test_sql_order_repository_and_risk_validation():
    """Verify repository save/get and basic risk validation behavior."""
    DATABASE_URL = "sqlite+aiosqlite:///:memory:"
    engine = create_async_engine(DATABASE_URL, echo=False, future=True)

    # create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    SessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with SessionLocal() as session:
        repo = SqlOrderRepository(session)
        oid = uuid4()
        order = OrderModel(
            id=oid,
            account_id=uuid4(),
            user_id=uuid4(),
            instrument_id=uuid4(),
            side="buy",
            type="market",
            price=1.2345,
            volume=100.0,
            status="pending",
        )
        saved = await repo.save(order)
        await session.commit()

        fetched = await repo.get_by_id(oid)
        assert fetched is not None
        assert str(fetched.id) == str(oid)

    # Risk manager tests
    class DummySettings:
        def __init__(self):
            self.is_live_trading = False

    settings = DummySettings()
    rm = RiskManager(settings)
    ok = rm.validate_order(1.0, 100.0)
    assert ok.approved

    too_large = rm.validate_order(1.0, 2_000_000.0)
    assert not too_large.approved

    # live trading guard
    with pytest.raises(LiveTradingDisabledError):
        rm.assert_live_trading_allowed()
